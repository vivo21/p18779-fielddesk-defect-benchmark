from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from support import LiveServer, create_order, worktree_path


@pytest.fixture(scope="module")
def version_live_server(tmp_path_factory):
    db_path = (
        tmp_path_factory.mktemp("version-concurrency")
        / "version-concurrency.db"
    )
    with LiveServer(worktree_path(), db_path, seed=True) as server:
        yield server


def test_d4_stale_version_returns_409_with_current_and_no_mutation(seeded_client):
    created = create_order(seeded_client, "验收版本冲突")
    order_id = created["id"]
    first = seeded_client.patch(
        f"/api/work-orders/{order_id}",
        json={"version": 1, "title": "验收版本冲突 第一次修改"},
    )
    assert first.status_code == 200, first.text
    assert first.json()["version"] == 2

    stale = seeded_client.patch(
        f"/api/work-orders/{order_id}",
        json={"version": 1, "title": "验收版本冲突 过期修改"},
    )
    assert stale.status_code == 409, stale.text
    payload = stale.json()
    assert payload["detail"] == "version_conflict"
    assert payload["current"]["id"] == order_id
    assert payload["current"]["version"] == 2
    assert payload["current"]["title"] == "验收版本冲突 第一次修改"

    fetched = seeded_client.get(f"/api/work-orders/{order_id}")
    assert fetched.status_code == 200
    assert fetched.json()["version"] == 2
    assert fetched.json()["title"] == "验收版本冲突 第一次修改"


def test_d4_version_conflict_precedes_invalid_transition(seeded_client):
    created = create_order(seeded_client, "验收冲突优先级")
    order_id = created["id"]
    first = seeded_client.patch(
        f"/api/work-orders/{order_id}",
        json={"version": 1, "title": "验收冲突优先级 第一次修改"},
    )
    assert first.status_code == 200, first.text

    stale = seeded_client.patch(
        f"/api/work-orders/{order_id}",
        json={
            "version": 1,
            "status": "done",
            "assignee_id": 1,
            "resolution": "不应写入",
        },
    )
    assert stale.status_code == 409, stale.text
    assert stale.json()["detail"] == "version_conflict"
    fetched = seeded_client.get(f"/api/work-orders/{order_id}").json()
    assert fetched["status"] == "open"
    assert fetched["version"] == 2
    assert fetched["resolution"] is None


def test_d4_success_increments_version_once(seeded_client):
    created = create_order(seeded_client, "验收版本递增")
    order_id = created["id"]
    first = seeded_client.patch(
        f"/api/work-orders/{order_id}",
        json={"version": 1, "title": "验收版本递增 第一次"},
    )
    assert first.status_code == 200
    assert first.json()["version"] == 2
    second = seeded_client.patch(
        f"/api/work-orders/{order_id}",
        json={"version": 2, "title": "验收版本递增 第二次"},
    )
    assert second.status_code == 200
    assert second.json()["version"] == 3


def test_d4_missing_version_is_422(seeded_client):
    created = create_order(seeded_client, "验收缺少版本")
    response = seeded_client.patch(
        f"/api/work-orders/{created['id']}", json={"title": "没有版本字段"}
    )
    assert response.status_code == 422


def test_d4_concurrent_same_version_is_atomic(version_live_server):
    """真实 HTTP 并发：同一 version 只允许一个请求提交并递增版本。"""

    base_url = version_live_server.base_url
    token = "验收并发原子性"
    failures = []
    with httpx.Client(base_url=base_url, timeout=20) as setup:
        for round_index in range(10):
            created = create_order(setup, f"{token} 基础 {round_index}")
            left_title = f"{token} 甲 {round_index}"
            right_title = f"{token} 乙 {round_index}"
            barrier = threading.Barrier(2)

            def worker(title: str):
                with httpx.Client(base_url=base_url, timeout=30) as client:
                    barrier.wait(timeout=20)
                    response = client.patch(
                        f"/api/work-orders/{created['id']}",
                        json={"version": 1, "title": title},
                    )
                    try:
                        body = response.json()
                    except ValueError:
                        body = {"raw": response.text}
                    return {"status": response.status_code, "body": body, "title": title}

            with ThreadPoolExecutor(max_workers=2) as pool:
                responses = list(pool.map(worker, [left_title, right_title]))

            final_response = setup.get(f"/api/work-orders/{created['id']}")
            final = (
                final_response.json()
                if final_response.status_code == 200
                else {"status": final_response.status_code, "text": final_response.text}
            )
            statuses = [item["status"] for item in responses]
            winners = [item for item in responses if item["status"] == 200]
            conflicts = [item for item in responses if item["status"] == 409]
            reason = ""
            if sorted(statuses) != [200, 409]:
                reason = f"状态码应为恰一个 200、一个 409，实际 {statuses}"
            elif len(winners) != 1 or len(conflicts) != 1:
                reason = "成功/冲突响应数量不正确"
            else:
                winner = winners[0]
                conflict = conflicts[0]
                if conflict["body"].get("detail") != "version_conflict":
                    reason = f"409 detail 不是 version_conflict：{conflict['body']}"
                elif winner["body"].get("version") != 2:
                    reason = f"成功响应 version 应为 2：{winner['body']}"
                elif final.get("version") != 2:
                    reason = f"最终 version 应为 2：{final}"
                elif final.get("title") != winner["title"]:
                    reason = (
                        f"最终 title 应等于成功请求 {winner['title']!r}，"
                        f"实际 {final.get('title')!r}"
                    )
                elif (
                    conflict["body"].get("current", {}).get("version") != 2
                    or conflict["body"].get("current", {}).get("title")
                    != winner["title"]
                ):
                    reason = (
                        "409 响应 current 未反映成功请求的最新状态："
                        f"{conflict['body'].get('current')}"
                    )
            if reason:
                failures.append(
                    {
                        "round": round_index,
                        "reason": reason,
                        "statuses": statuses,
                        "responses": [
                            {
                                "status": item["status"],
                                "title": item["body"].get("title"),
                                "version": item["body"].get("version"),
                                "detail": item["body"].get("detail"),
                            }
                            for item in responses
                        ],
                        "final": {
                            "status": final.get("status", 200),
                            "title": final.get("title"),
                            "version": final.get("version"),
                        },
                    }
                )
                break

    assert not failures, (
        "并发同版本 PATCH 必须原子提交："
        + json.dumps(failures, ensure_ascii=False, indent=2)
    )
