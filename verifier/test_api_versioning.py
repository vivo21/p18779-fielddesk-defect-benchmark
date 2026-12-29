from __future__ import annotations

from support import create_order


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
