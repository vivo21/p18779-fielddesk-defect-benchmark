"""独立验收测试的公共支撑代码。"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

import httpx


def worktree_path() -> Path:
    configured = os.environ.get("FIELDDESK_WORKTREE")
    if configured:
        return Path(configured).resolve()
    return Path(__file__).resolve().parents[1].resolve()


def backend_dir() -> Path:
    return worktree_path() / "backend"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def find_edge() -> Optional[str]:
    configured = os.environ.get("FIELDDESK_EDGE_PATH")
    candidates = [
        configured,
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/usr/bin/microsoft-edge",
        "/usr/bin/google-chrome",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


class LiveServer:
    """启动候选工程自己的 Uvicorn，并等待真实健康检查。"""

    def __init__(
        self,
        worktree: Path,
        db_path: Path,
        *,
        seed: bool = True,
        static_dir: Optional[Path] = None,
        log_path: Optional[Path] = None,
    ) -> None:
        self.worktree = worktree.resolve()
        self.db_path = db_path
        self.seed = seed
        self.static_dir = static_dir or self.worktree / "web" / "dist"
        self.log_path = log_path or db_path.with_suffix(".log")
        self.proc: Optional[subprocess.Popen] = None
        self.base_url = ""
        self._log_handle = None

    def __enter__(self) -> "LiveServer":
        if not (self.static_dir / "index.html").is_file():
            raise RuntimeError(
                f"前端构建不存在：{self.static_dir / 'index.html'}；请先执行 pnpm build"
            )
        port = free_port()
        self.base_url = f"http://127.0.0.1:{port}"
        env = os.environ.copy()
        env["FIELDDESK_DB_PATH"] = str(self.db_path)
        env["FIELDDESK_SEED"] = "1" if self.seed else "0"
        env["FIELDDESK_STATIC_DIR"] = str(self.static_dir)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        backend = self.worktree / "backend"
        env["PYTHONPATH"] = os.pathsep.join(
            [str(backend), env.get("PYTHONPATH", "")]
        )
        self._log_handle = open(self.log_path, "w", encoding="utf-8")
        command = [
            sys.executable,
            "-m",
            "uvicorn",
            "fielddesk.main:app",
            "--app-dir",
            str(backend),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
            "--no-access-log",
        ]
        self.proc = subprocess.Popen(
            command,
            cwd=self.worktree,
            env=env,
            stdout=self._log_handle,
            stderr=subprocess.STDOUT,
            text=True,
        )
        deadline = time.monotonic() + 40
        last_error = ""
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(
                    f"Uvicorn 提前退出，退出码 {self.proc.returncode}；日志：\n{self.read_log()}"
                )
            try:
                response = httpx.get(f"{self.base_url}/api/health", timeout=1.5)
                if response.status_code == 200:
                    return self
                last_error = f"HTTP {response.status_code}"
            except Exception as exc:  # noqa: BLE001 - 启动期间连接失败属正常重试
                last_error = repr(exc)
            time.sleep(0.15)
        raise RuntimeError(
            f"等待服务启动超时：{last_error}；日志：\n{self.read_log()}"
        )

    def read_log(self) -> str:
        try:
            return self.log_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=10)
        if self._log_handle is not None:
            self._log_handle.close()
            self._log_handle = None


class DelayedApiProxy:
    """转发到真实应用，并只让指定搜索条件的接口响应晚到。

    页面与静态资源也经代理访问，保证接口仍是同源请求。这样浏览器取消旧请求时，
    网络层会真正取消，而不是只在页面内伪造一个延迟 Promise。
    """

    def __init__(
        self,
        upstream_base_url: str,
        delayed_search: str,
        *,
        delay_seconds: float = 1.8,
    ) -> None:
        self.upstream_base_url = upstream_base_url.rstrip("/")
        self.delayed_search = delayed_search
        self.delay_seconds = delay_seconds
        self.seen = threading.Event()
        self.base_url = ""
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    def __enter__(self) -> "DelayedApiProxy":
        proxy = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format, *args):  # noqa: A002
                return

            def do_GET(self):  # noqa: N802
                parsed = urlparse(self.path)
                query = parse_qs(parsed.query)
                should_delay = (
                    parsed.path == "/api/work-orders"
                    and query.get("search") == [proxy.delayed_search]
                )
                if should_delay:
                    proxy.seen.set()
                    time.sleep(proxy.delay_seconds)
                headers = {
                    key: value
                    for key, value in self.headers.items()
                    if key.lower()
                    not in {"host", "connection", "accept-encoding"}
                }
                headers["Accept-Encoding"] = "identity"
                try:
                    with httpx.Client(
                        base_url=proxy.upstream_base_url, timeout=30
                    ) as client:
                        upstream = client.get(self.path, headers=headers)
                    body = upstream.content
                    self.send_response(upstream.status_code)
                    for key, value in upstream.headers.items():
                        if key.lower() in {
                            "content-length",
                            "transfer-encoding",
                            "connection",
                            "content-encoding",
                        }:
                            continue
                        self.send_header(key, value)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    if self.command != "HEAD":
                        self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    return
                except Exception as exc:  # noqa: BLE001 - 代理错误回传为 502
                    try:
                        payload = f"代理失败：{type(exc).__name__}".encode("utf-8")
                        self.send_response(502)
                        self.send_header("Content-Type", "text/plain; charset=utf-8")
                        self.send_header("Content-Length", str(len(payload)))
                        self.end_headers()
                        self.wfile.write(payload)
                    except OSError:
                        return

            def do_HEAD(self):  # noqa: N802
                return self.do_GET()

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        port = int(self._server.server_address[1])
        self.base_url = f"http://127.0.0.1:{port}"
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="fielddesk-verifier-proxy",
            daemon=True,
        )
        self._thread.start()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                response = httpx.get(f"{self.base_url}/api/health", timeout=1)
                if response.status_code == 200:
                    return self
            except Exception:  # noqa: BLE001 - 启动期间连接失败属正常重试
                pass
            time.sleep(0.05)
        self.__exit__(None, None, None)
        raise RuntimeError("延迟代理启动失败")

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None


DEFAULT_DUE = "2027-06-01T09:00:00Z"


def create_order(
    client: Any,
    title: str,
    *,
    customer: str = "验收客户",
    site: str = "验收站点",
    priority: int = 2,
    due_at: str = DEFAULT_DUE,
    assignee_id: Optional[int] = None,
    description: str = "独立验收测试使用的虚构工单。",
) -> dict:
    payload = {
        "title": title,
        "description": description,
        "customer": customer,
        "site": site,
        "priority": priority,
        "due_at": due_at,
    }
    if assignee_id is not None:
        payload["assignee_id"] = assignee_id
    response = client.post("/api/work-orders", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def transition_to(
    client: Any,
    order: dict,
    target_status: str,
    *,
    assignee_id: int = 1,
    resolution: str = "验收完成。",
) -> dict:
    """通过合法路径把新建工单推进到指定状态；只用于测试数据准备。"""

    current = order
    order_id = current["id"]
    if target_status == "open":
        return current
    if target_status == "cancelled":
        response = client.patch(
            f"/api/work-orders/{order_id}",
            json={"version": current["version"], "status": "cancelled"},
        )
        assert response.status_code == 200, response.text
        return response.json()
    if target_status == "scheduled":
        response = client.patch(
            f"/api/work-orders/{order_id}",
            json={
                "version": current["version"],
                "status": "scheduled",
                "assignee_id": assignee_id,
            },
        )
        assert response.status_code == 200, response.text
        return response.json()
    if target_status == "in_progress":
        scheduled = transition_to(
            client, current, "scheduled", assignee_id=assignee_id
        )
        response = client.patch(
            f"/api/work-orders/{order_id}",
            json={"version": scheduled["version"], "status": "in_progress"},
        )
        assert response.status_code == 200, response.text
        return response.json()
    if target_status == "done":
        started = transition_to(
            client, current, "in_progress", assignee_id=assignee_id
        )
        response = client.patch(
            f"/api/work-orders/{order_id}",
            json={
                "version": started["version"],
                "status": "done",
                "resolution": resolution,
            },
        )
        assert response.status_code == 200, response.text
        return response.json()
    raise ValueError(f"unknown target status: {target_status}")


def detail_error(response: httpx.Response | Any) -> str:
    payload = response.json()
    detail = payload.get("detail")
    return detail if isinstance(detail, str) else ""
