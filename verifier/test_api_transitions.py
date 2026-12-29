from __future__ import annotations

from support import create_order, transition_to


def test_d5_open_cannot_skip_to_done(seeded_client):
    created = create_order(seeded_client, "验收跳过流转")
    response = seeded_client.patch(
        f"/api/work-orders/{created['id']}",
        json={
            "version": 1,
            "status": "done",
            "assignee_id": 1,
            "resolution": "试图跳过排期与处理中",
        },
    )
    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "invalid_transition"
    fetched = seeded_client.get(f"/api/work-orders/{created['id']}").json()
    assert fetched["status"] == "open"
    assert fetched["version"] == 1
    assert fetched["completed_at"] is None


def test_d5_scheduled_requires_assignee(seeded_client):
    created = create_order(seeded_client, "验收排期缺负责人")
    response = seeded_client.patch(
        f"/api/work-orders/{created['id']}",
        json={"version": 1, "status": "scheduled"},
    )
    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "assignee_required"
    fetched = seeded_client.get(f"/api/work-orders/{created['id']}").json()
    assert fetched["status"] == "open"
    assert fetched["version"] == 1
    assert fetched["assignee_id"] is None


def test_d5_assignee_cannot_be_removed_from_active_order(seeded_client):
    created = create_order(seeded_client, "验收移除负责人")
    scheduled = transition_to(seeded_client, created, "scheduled")
    started = transition_to(seeded_client, scheduled, "in_progress")
    response = seeded_client.patch(
        f"/api/work-orders/{started['id']}",
        json={"version": started["version"], "assignee_id": None},
    )
    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "assignee_required"
    fetched = seeded_client.get(f"/api/work-orders/{started['id']}").json()
    assert fetched["assignee_id"] == 1
    assert fetched["status"] == "in_progress"


def test_d5_done_requires_resolution_and_sets_completed_at(seeded_client):
    created = create_order(seeded_client, "验收完成条件")
    started = transition_to(seeded_client, created, "in_progress")
    missing = seeded_client.patch(
        f"/api/work-orders/{started['id']}",
        json={"version": started["version"], "status": "done"},
    )
    assert missing.status_code == 409, missing.text
    assert missing.json()["detail"] == "resolution_required"
    still_started = seeded_client.get(
        f"/api/work-orders/{started['id']}"
    ).json()
    assert still_started["status"] == "in_progress"
    assert still_started["completed_at"] is None
    assert still_started["version"] == started["version"]

    blank = seeded_client.patch(
        f"/api/work-orders/{started['id']}",
        json={
            "version": started["version"],
            "status": "done",
            "resolution": "   ",
        },
    )
    assert blank.status_code == 409
    assert blank.json()["detail"] == "resolution_required"

    completed = seeded_client.patch(
        f"/api/work-orders/{started['id']}",
        json={
            "version": started["version"],
            "status": "done",
            "resolution": "已更换密封件并完成保压测试。",
        },
    )
    assert completed.status_code == 200, completed.text
    body = completed.json()
    assert body["status"] == "done"
    assert body["completed_at"] is not None
    assert body["completed_at"].endswith("Z")
    assert body["version"] == started["version"] + 1


def test_d5_done_is_terminal(seeded_client):
    created = create_order(seeded_client, "验收完成终态")
    done = transition_to(seeded_client, created, "done")
    response = seeded_client.patch(
        f"/api/work-orders/{done['id']}",
        json={"version": done["version"], "title": "终态之后再次修改"},
    )
    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "terminal_state"
    fetched = seeded_client.get(f"/api/work-orders/{done['id']}").json()
    assert fetched["title"] == "验收完成终态"
    assert fetched["version"] == done["version"]


def test_d5_terminal_state_precedes_transition_validation(seeded_client):
    created = create_order(seeded_client, "验收终态优先")
    done = transition_to(seeded_client, created, "done")
    response = seeded_client.patch(
        f"/api/work-orders/{done['id']}",
        json={"version": done["version"], "status": "open"},
    )
    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "terminal_state"


def test_d5_cancelled_allowed_from_open_and_then_terminal(seeded_client):
    created = create_order(seeded_client, "验收取消终态")
    cancelled = seeded_client.patch(
        f"/api/work-orders/{created['id']}",
        json={"version": 1, "status": "cancelled"},
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    second = seeded_client.patch(
        f"/api/work-orders/{created['id']}",
        json={"version": cancelled.json()["version"], "title": "取消后再次修改"},
    )
    assert second.status_code == 409
    assert second.json()["detail"] == "terminal_state"


def test_d5_in_progress_cannot_be_cancelled(seeded_client):
    created = create_order(seeded_client, "验收处理中不可取消")
    started = transition_to(seeded_client, created, "in_progress")
    response = seeded_client.patch(
        f"/api/work-orders/{started['id']}",
        json={"version": started["version"], "status": "cancelled"},
    )
    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "invalid_transition"
    fetched = seeded_client.get(f"/api/work-orders/{started['id']}").json()
    assert fetched["status"] == "in_progress"
    assert fetched["version"] == started["version"]


def test_d5_backward_transition_is_rejected(seeded_client):
    created = create_order(seeded_client, "验收回退流转")
    started = transition_to(seeded_client, created, "in_progress")
    response = seeded_client.patch(
        f"/api/work-orders/{started['id']}",
        json={"version": started["version"], "status": "open"},
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "invalid_transition"


def test_d5_unknown_assignee_is_422(seeded_client):
    created = create_order(seeded_client, "验收未知负责人")
    response = seeded_client.patch(
        f"/api/work-orders/{created['id']}",
        json={"version": 1, "status": "scheduled", "assignee_id": 999999},
    )
    assert response.status_code == 422, response.text
    assert response.json()["detail"] == "unknown_assignee"
    fetched = seeded_client.get(f"/api/work-orders/{created['id']}").json()
    assert fetched["status"] == "open"
    assert fetched["version"] == 1


def test_d5_transition_table_is_complete(seeded_client):
    allowed_cases = [
        ("open", "scheduled", {"assignee_id": 1}),
        ("open", "cancelled", {}),
        ("scheduled", "in_progress", {}),
        ("scheduled", "cancelled", {}),
        ("in_progress", "done", {"resolution": "全边测试完成。"}),
    ]
    for index, (start_status, target_status, extra) in enumerate(allowed_cases):
        created = create_order(
            seeded_client, f"验收全边允许 {index} {start_status}到{target_status}"
        )
        prepared = transition_to(seeded_client, created, start_status)
        response = seeded_client.patch(
            f"/api/work-orders/{prepared['id']}",
            json={
                "version": prepared["version"],
                "status": target_status,
                **extra,
            },
        )
        assert response.status_code == 200, (
            f"{start_status}→{target_status} 应允许：{response.text}"
        )
        assert response.json()["status"] == target_status

    forbidden_cases = [
        ("open", "in_progress"),
        ("open", "done"),
        ("scheduled", "open"),
        ("scheduled", "done"),
        ("in_progress", "open"),
        ("in_progress", "scheduled"),
        ("in_progress", "cancelled"),
    ]
    for index, (start_status, target_status) in enumerate(forbidden_cases):
        created = create_order(
            seeded_client, f"验收全边拒绝 {index} {start_status}到{target_status}"
        )
        prepared = transition_to(seeded_client, created, start_status)
        payload = {
            "version": prepared["version"],
            "status": target_status,
            "assignee_id": 1,
        }
        if target_status == "done":
            payload["resolution"] = "试图跳过前置状态。"
        response = seeded_client.patch(
            f"/api/work-orders/{prepared['id']}", json=payload
        )
        assert response.status_code == 409, (
            f"{start_status}→{target_status} 应拒绝：{response.text}"
        )
        assert response.json()["detail"] == "invalid_transition"
        fetched = seeded_client.get(
            f"/api/work-orders/{prepared['id']}"
        ).json()
        assert fetched["status"] == start_status
        assert fetched["version"] == prepared["version"]
