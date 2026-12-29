#!/usr/bin/env python3
"""针对参考实现生成可重跑的页面截图与 DOM 断言清单。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import httpx
from playwright.sync_api import Page, expect, sync_playwright

from support import LiveServer, create_order, find_edge


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n", f"不是有效的 PNG：{path}"
    width, height = struct.unpack(">II", header[16:24])
    return int(width), int(height)


def git_commit(path: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "HEAD"],
        text=True,
        capture_output=True,
    )
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def load_app(page: Page, base_url: str) -> None:
    page.goto(base_url, wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name="现场派单台")).to_be_visible()
    expect(page.get_by_test_id("work-order-row").first).to_be_visible()
    page.evaluate("window.scrollTo(0, 0)")


def no_long_latin_text(page: Page, where: str) -> str:
    text = page.locator("body").inner_text()
    matches = re.findall(r"[A-Za-z]{4,}", text)
    assert not matches, f"{where} 出现拉丁字母文案：{matches}"
    return text


def create_api_order(http: httpx.Client, title: str, **kwargs) -> dict:
    return create_order(http, title, **kwargs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worktree", required=True, help="包含参考实现的 Git 工作区")
    parser.add_argument(
        "--output", default="evidence/screenshots", help="截图与 manifest 输出目录"
    )
    args = parser.parse_args()

    worktree = Path(args.worktree).resolve()
    output = Path(args.output)
    if not output.is_absolute():
        output = (Path.cwd() / output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    for old in output.glob("*.png"):
        old.unlink()
    manifest_path = output / "manifest.json"
    if manifest_path.exists():
        manifest_path.unlink()

    entries: list[dict] = []
    with sync_playwright() as playwright:
        executable = find_edge()
        browser = playwright.chromium.launch(
            headless=True, executable_path=executable
        )
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            locale="zh-CN",
            timezone_id="UTC",
        )
        page = context.new_page()

        def save(
            name: str,
            *,
            caption: str,
            defect: str,
            full_page: bool,
            assertions: dict,
        ) -> None:
            page.evaluate("window.scrollTo(0, 0)")
            target = output / name
            page.screenshot(path=str(target), full_page=full_page)
            width, height = png_dimensions(target)
            entries.append(
                {
                    "file": name,
                    "caption": caption,
                    "defect": defect,
                    "viewport": {"width": 1440, "height": 900},
                    "image": {"width": width, "height": height},
                    "full_page": full_page,
                    "sha256": sha256_file(target),
                    "dom_assertions": assertions,
                }
            )

        with LiveServer(
            worktree,
            Path(tempfile.gettempdir()) / f"fielddesk-capture-{os.getpid()}.db",
            seed=True,
        ) as server:
            with httpx.Client(base_url=server.base_url, timeout=15) as http:
                # 01 主视图
                load_app(page, server.base_url)
                expect(page.get_by_test_id("summary-total")).to_have_text(
                    "全部工单24"
                )
                expect(page.get_by_test_id("work-order-row")).to_have_count(8)
                no_long_latin_text(page, "主视图")
                save(
                    "01-main-view.png",
                    caption="主视图：24 条演示工单，汇总七张卡片，每页 8 条，1440×900 视口整页截图",
                    defect="主视图 / 汇总与列表",
                    full_page=True,
                    assertions={
                        "summary_total": "全部工单24",
                        "visible_rows": 8,
                        "pagination": "共 24 条，第 1 / 3 页",
                        "latin_text_4plus": "none",
                    },
                )

                # 02 字面百分号搜索
                page.get_by_test_id("search-input").fill("50%")
                expect(page.get_by_test_id("summary-total")).to_have_text(
                    "全部工单1"
                )
                expect(page.get_by_test_id("work-order-row")).to_have_count(1)
                expect(page.get_by_test_id("work-order-row")).to_contain_text(
                    "更换 50% 减压阀"
                )
                save(
                    "02-literal-search.png",
                    caption="D1：搜索字面 50% 只返回含 50% 的工单，不返回 50A 工单",
                    defect="D1 搜索转义",
                    full_page=True,
                    assertions={
                        "search": "50%",
                        "summary_total": "全部工单1",
                        "visible_rows": 1,
                        "row_title": "更换 50% 减压阀",
                    },
                )

                # 03 全筛选集汇总
                token = "证据汇总九条"
                for index in range(9):
                    create_api_order(http, f"{token} 第{index + 1}条")
                load_app(page, server.base_url)
                page.get_by_test_id("search-input").fill(token)
                expect(page.get_by_test_id("summary-total")).to_have_text(
                    "全部工单9"
                )
                expect(page.get_by_test_id("summary-open")).to_have_text("待派单9")
                expect(page.get_by_test_id("work-order-row")).to_have_count(8)
                expect(page.get_by_test_id("pagination-summary")).to_contain_text(
                    "第 1 / 2 页"
                )
                save(
                    "03-full-summary.png",
                    caption="D2：筛选到 9 条但当前页 8 条时，汇总仍显示全部 9 条",
                    defect="D2 全量汇总",
                    full_page=True,
                    assertions={
                        "search_token": token,
                        "summary_total": "全部工单9",
                        "summary_open": "待派单9",
                        "visible_rows": 8,
                        "pagination": "第 1 / 2 页",
                    },
                )

                # 04 翻页保留筛选
                page.get_by_test_id("status-filter").select_option("open")
                page.get_by_test_id("due-filter").fill("2027-06-01")
                expect(page.get_by_test_id("summary-total")).to_have_text(
                    "全部工单9"
                )
                expect(page.get_by_test_id("work-order-row")).to_have_count(8)
                page.get_by_test_id("page-next").click()
                expect(page.get_by_test_id("search-input")).to_have_value(token)
                expect(page.get_by_test_id("status-filter")).to_have_value("open")
                expect(page.get_by_test_id("due-filter")).to_have_value("2027-06-01")
                expect(page.get_by_test_id("summary-total")).to_have_text(
                    "全部工单9"
                )
                expect(page.get_by_test_id("work-order-row")).to_have_count(1)
                expect(page.get_by_test_id("work-order-row")).to_contain_text(token)
                expect(page.get_by_test_id("pagination-summary")).to_contain_text(
                    "第 2 / 2 页"
                )
                save(
                    "04-pagination-filter-kept.png",
                    caption="D8：点击下一页后搜索词、汇总与筛选结果保持，页面显示第 2 / 2 页",
                    defect="D8 翻页保留筛选",
                    full_page=True,
                    assertions={
                        "search_value_preserved": token,
                        "status_value_preserved": "open",
                        "due_value_preserved": "2027-06-01",
                        "summary_total": "全部工单9",
                        "visible_rows": 1,
                        "pagination": "第 2 / 2 页",
                    },
                )

                # 05 UTC 日期边界
                date_token = "证据日期边界"
                create_api_order(
                    http,
                    f"{date_token} 当日",
                    due_at="2027-02-10T23:59:59Z",
                )
                create_api_order(
                    http,
                    f"{date_token} 次日",
                    due_at="2027-02-11T00:00:00Z",
                )
                load_app(page, server.base_url)
                page.get_by_test_id("search-input").fill(date_token)
                page.get_by_test_id("due-filter").fill("2027-02-10")
                expect(page.get_by_test_id("summary-total")).to_have_text(
                    "全部工单1"
                )
                expect(page.get_by_test_id("work-order-row")).to_have_count(1)
                expect(page.get_by_test_id("work-order-row")).to_contain_text(
                    f"{date_token} 当日"
                )
                save(
                    "05-due-boundary.png",
                    caption="D3：截止日期筛选 2027-02-10 包含当日 23:59:59，排除次日零点",
                    defect="D3 UTC 日期边界",
                    full_page=True,
                    assertions={
                        "search_token": date_token,
                        "due_filter": "2027-02-10",
                        "summary_total": "全部工单1",
                        "row_title": f"{date_token} 当日",
                    },
                )

                # 06 详情抽屉打开
                load_app(page, server.base_url)
                page.get_by_test_id("search-input").fill("VX-2 型离心泵检修")
                expect(page.get_by_test_id("work-order-row")).to_have_count(1)
                page.get_by_test_id("work-order-row").click()
                expect(page.get_by_test_id("detail-drawer")).to_be_visible()
                expect(page.get_by_test_id("save-button")).to_be_visible()
                expect(page.get_by_test_id("detail-drawer")).to_contain_text(
                    "工单-1003"
                )
                expect(page.get_by_test_id("detail-drawer")).to_contain_text(
                    "林知远"
                )
                no_long_latin_text(page, "详情抽屉")
                save(
                    "06-drawer-open.png",
                    caption="主交互：打开工单-1003 详情抽屉，显示状态、负责人、处理结果与保存按钮",
                    defect="主视图 / 详情抽屉",
                    full_page=False,
                    assertions={
                        "drawer": "visible",
                        "reference": "工单-1003",
                        "assignee": "林知远",
                        "save_button": "visible",
                        "latin_text_4plus": "none",
                    },
                )

                # 07 保存成功
                success = create_api_order(http, "证据保存成功")
                load_app(page, server.base_url)
                page.get_by_test_id("search-input").fill("证据保存成功")
                expect(page.get_by_test_id("work-order-row")).to_have_count(1)
                page.get_by_test_id("work-order-row").click()
                expect(page.get_by_test_id("save-button")).to_be_visible()
                page.get_by_test_id("detail-status").select_option("scheduled")
                page.get_by_test_id("detail-assignee").select_option("1")
                page.get_by_test_id("save-button").click()
                expect(page.get_by_test_id("toast")).to_have_text("工单已更新")
                expect(page.get_by_test_id("detail-drawer")).to_have_count(0)
                save(
                    "07-save-success.png",
                    caption="保存成功：完成排期与负责人分派后抽屉关闭并提示“工单已更新”",
                    defect="主交互 / 保存成功",
                    full_page=False,
                    assertions={
                        "toast": "工单已更新",
                        "drawer": "closed",
                        "status": "scheduled",
                        "assignee": "林知远",
                    },
                )

                # 08 版本冲突提示
                conflict = create_api_order(http, "证据版本冲突")
                load_app(page, server.base_url)
                page.get_by_test_id("search-input").fill("证据版本冲突")
                expect(page.get_by_test_id("work-order-row")).to_have_count(1)
                page.get_by_test_id("work-order-row").click()
                expect(page.get_by_test_id("save-button")).to_be_visible()
                changed = http.patch(
                    f"/api/work-orders/{conflict['id']}",
                    json={
                        "version": conflict["version"],
                        "title": "证据版本冲突 已被其他调度员更新",
                    },
                )
                assert changed.status_code == 200, changed.text
                page.get_by_test_id("save-button").click()
                expect(page.get_by_test_id("detail-drawer")).to_be_visible()
                expect(page.get_by_test_id("drawer-error")).to_contain_text(
                    "工单已被其他人更新，请重新加载后再试。"
                )
                toast_texts = page.get_by_test_id("toast").all_inner_texts()
                assert "工单已更新" not in " ".join(toast_texts)
                save(
                    "08-version-conflict.png",
                    caption="D4/D9：使用过期版本保存后抽屉保持打开并显示中文版本冲突提示，不出现成功提示",
                    defect="D4/D9 版本冲突与错误处理",
                    full_page=False,
                    assertions={
                        "drawer": "visible",
                        "error": "工单已被其他人更新，请重新加载后再试。",
                        "success_toast": "absent",
                    },
                )

        context.close()
        browser.close()

    hashes = [entry["sha256"] for entry in entries]
    assert len(hashes) == len(set(hashes)), "截图哈希出现重复"
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "worktree": str(worktree),
        "commit": git_commit(worktree),
        "browser": "Microsoft Edge (Chromium), headless",
        "viewport": {"width": 1440, "height": 900},
        "screenshot_count": len(entries),
        "unique_sha256": len(set(hashes)),
        "screenshots": entries,
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({"output": str(output), "screenshots": len(entries)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
