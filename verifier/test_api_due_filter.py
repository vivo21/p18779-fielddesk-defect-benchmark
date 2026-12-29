from __future__ import annotations

from support import create_order


def test_d3_due_before_includes_entire_utc_day(seeded_client):
    token = "验收日期边界"
    before_day = create_order(
        seeded_client, f"{token} 前一日", due_at="2027-02-09T23:59:59Z"
    )
    start_of_day = create_order(
        seeded_client, f"{token} 零点", due_at="2027-02-10T00:00:00Z"
    )
    end_of_day = create_order(
        seeded_client, f"{token} 当日末", due_at="2027-02-10T23:59:59.999999Z"
    )
    next_day = create_order(
        seeded_client, f"{token} 次日", due_at="2027-02-11T00:00:00Z"
    )
    response = seeded_client.get(
        "/api/work-orders",
        params={"search": token, "due_before": "2027-02-10", "page_size": 50},
    )
    assert response.status_code == 200
    payload = response.json()
    ids = {item["id"] for item in payload["items"]}
    assert ids == {before_day["id"], start_of_day["id"], end_of_day["id"]}
    assert next_day["id"] not in ids
    assert payload["total"] == 3
    assert payload["summary"]["total"] == 3


def test_d3_due_before_combines_with_status_and_search(seeded_client):
    token = "验收日期组合"
    open_due = create_order(
        seeded_client, f"{token} 待派", due_at="2027-02-12T10:00:00Z"
    )
    cancelled = create_order(
        seeded_client, f"{token} 取消", due_at="2027-02-12T11:00:00Z"
    )
    cancelled = transition_to_cancelled(seeded_client, cancelled)
    after = create_order(
        seeded_client, f"{token} 次日", due_at="2027-02-13T00:00:00Z"
    )
    response = seeded_client.get(
        "/api/work-orders",
        params={
            "search": token,
            "status": "open",
            "due_before": "2027-02-12",
            "page_size": 50,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert [item["id"] for item in payload["items"]] == [open_due["id"]]
    assert payload["summary"]["total"] == 1
    assert cancelled["id"] != open_due["id"]
    assert after["id"] not in {item["id"] for item in payload["items"]}


def transition_to_cancelled(client, order: dict) -> dict:
    response = client.patch(
        f"/api/work-orders/{order['id']}",
        json={"version": order["version"], "status": "cancelled"},
    )
    assert response.status_code == 200, response.text
    return response.json()
