from __future__ import annotations

from support import create_order, transition_to


def test_d1_percent_is_literal(client):
    prefix = "验收百分号"
    target = create_order(client, f"{prefix} 50% 阀门")
    create_order(client, f"{prefix} 50A 阀门")
    create_order(client, f"{prefix} 普通阀门")
    response = client.get(
        "/api/work-orders", params={"search": f"{prefix} 50%", "page_size": 50}
    )
    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [target["id"]]


def test_d1_underscore_is_literal(client):
    prefix = "验收下划线"
    target = create_order(client, f"{prefix}_夜班")
    create_order(client, f"{prefix}A夜班")
    response = client.get(
        "/api/work-orders", params={"search": f"{prefix}_", "page_size": 50}
    )
    assert response.status_code == 200
    ids = [item["id"] for item in response.json()["items"]]
    assert ids == [target["id"]]


def test_d1_backslash_is_literal(client):
    prefix = "验收反斜杠"
    target = create_order(client, f"{prefix} \\ 阀门")
    create_order(client, f"{prefix} X 阀门")
    response = client.get(
        "/api/work-orders", params={"search": f"{prefix} \\", "page_size": 50}
    )
    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [target["id"]]


def test_d1_search_is_case_insensitive_across_customer_and_trims(client):
    created = create_order(client, "验收大小写 普通", customer="验收客户 AB-7")
    create_order(client, "验收大小写 其他", customer="验收客户 CD-9")
    response = client.get(
        "/api/work-orders",
        params={"search": "   验收客户 ab-7   ", "page_size": 50},
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["customer"] == "验收客户 AB-7"

    by_reference = client.get(
        "/api/work-orders",
        params={"search": created["reference"], "page_size": 50},
    )
    assert by_reference.status_code == 200
    assert [item["id"] for item in by_reference.json()["items"]] == [
        created["id"]
    ]


def test_d2_summary_uses_full_filtered_set(client):
    token = "验收汇总九条"
    for index in range(9):
        create_order(client, f"{token} 第{index + 1}条")
    response = client.get(
        "/api/work-orders", params={"search": token, "page_size": 8, "page": 1}
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 9
    assert payload["total_pages"] == 2
    assert len(payload["items"]) == 8
    assert payload["summary"]["total"] == 9
    assert payload["summary"]["by_status"] == {
        "open": 9,
        "scheduled": 0,
        "in_progress": 0,
        "done": 0,
        "cancelled": 0,
    }
    assert payload["summary"]["unassigned"] == 9


def test_d2_empty_result_has_complete_zero_summary(client):
    response = client.get(
        "/api/work-orders",
        params={"search": "不存在的验收关键词", "page_size": 8},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 0
    assert payload["total_pages"] == 0
    assert payload["items"] == []
    assert payload["summary"] == {
        "total": 0,
        "by_status": {
            "open": 0,
            "scheduled": 0,
            "in_progress": 0,
            "done": 0,
            "cancelled": 0,
        },
        "unassigned": 0,
    }


def test_d2_summary_respects_status_filter(seeded_client):
    token = "验收状态汇总"
    for index in range(3):
        create_order(seeded_client, f"{token} 待派{index}")
    for index in range(2):
        scheduled = create_order(seeded_client, f"{token} 排期{index}")
        transition_to(seeded_client, scheduled, "scheduled")
    done = create_order(seeded_client, f"{token} 已完成")
    transition_to(seeded_client, done, "done")

    response = seeded_client.get(
        "/api/work-orders",
        params={"search": token, "status": "open", "page_size": 8},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 3
    assert payload["summary"]["total"] == 3
    assert payload["summary"]["by_status"]["open"] == 3
    assert payload["summary"]["by_status"]["scheduled"] == 0
    assert payload["summary"]["by_status"]["done"] == 0
    assert payload["summary"]["unassigned"] == 3


def test_d2_pagination_is_complete_and_deterministic(client):
    token = "验收排序分页"
    specifications = [
        (4, "2027-06-03T09:00:00Z"),
        (4, "2027-06-02T09:00:00Z"),
        (4, "2027-06-02T09:00:00Z"),
        (2, "2027-06-01T09:00:00Z"),
        (1, "2027-06-04T09:00:00Z"),
    ]
    created = [
        create_order(client, f"{token} 第{index}条", priority=priority, due_at=due)
        for index, (priority, due) in enumerate(specifications)
    ]
    expected = sorted(
        created,
        key=lambda item: (-item["priority"], item["due_at"], item["id"]),
    )
    collected: list[int] = []
    for page in (1, 2, 3):
        response = client.get(
            "/api/work-orders",
            params={"search": token, "page": page, "page_size": 2},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["total"] == 5
        assert payload["total_pages"] == 3
        collected.extend(item["id"] for item in payload["items"])
    assert collected == [item["id"] for item in expected]
    assert len(collected) == len(set(collected)) == 5
