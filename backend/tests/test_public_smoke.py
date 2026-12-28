from __future__ import annotations


def make_order(client, *, title: str, priority: int = 2, due_at: str = "2027-03-01T09:00:00Z"):
    response = client.post(
        "/api/work-orders",
        json={
            "title": title,
            "description": "公开冒烟测试数据",
            "customer": "测试客户",
            "site": "测试站点",
            "priority": priority,
            "due_at": due_at,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_then_read_round_trip(client):
    created = make_order(client, title="冒烟测试工单", priority=3)
    assert created["reference"].startswith("工单-")
    assert created["status"] == "open"
    assert created["version"] == 1
    assert created["assignee"] is None

    fetched = client.get(f"/api/work-orders/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "冒烟测试工单"
    assert fetched.json()["due_at"] == "2027-03-01T09:00:00Z"


def test_list_orders_by_priority_then_due_date_then_id(client):
    low = make_order(client, title="低优先级", priority=1, due_at="2027-03-01T09:00:00Z")
    high_late = make_order(client, title="高优先级较晚", priority=4, due_at="2027-03-03T09:00:00Z")
    high_early = make_order(client, title="高优先级较早", priority=4, due_at="2027-03-02T09:00:00Z")

    response = client.get("/api/work-orders", params={"page_size": 10})
    assert response.status_code == 200
    ids = [item["id"] for item in response.json()["items"]]
    assert ids == [high_early["id"], high_late["id"], low["id"]]
    assert response.json()["total"] == 3
    assert response.json()["total_pages"] == 1


def test_status_filter_returns_matching_orders(client):
    open_order = make_order(client, title="待处理工单")
    response = client.post(
        "/api/work-orders",
        json={
            "title": "测试过滤器数据",
            "customer": "测试客户",
            "site": "测试站点",
            "priority": 2,
            "due_at": "2027-03-01T09:00:00Z",
        },
    )
    assert response.status_code == 201

    filtered = client.get("/api/work-orders", params={"status": "open", "page_size": 10})
    assert filtered.status_code == 200
    ids = {item["id"] for item in filtered.json()["items"]}
    assert open_order["id"] in ids
    assert response.json()["id"] in ids


def test_plain_text_search_matches_title_and_customer(client):
    target = make_order(client, title="冷却水泵检修")
    make_order(client, title="照明回路检查")
    response = client.get("/api/work-orders", params={"search": "冷却水泵", "page_size": 10})
    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [target["id"]]


def test_valid_status_path_updates_version_each_time(seeded_client):
    created = make_order(seeded_client, title="合法状态路径")
    order_id = created["id"]

    scheduled = seeded_client.patch(
        f"/api/work-orders/{order_id}",
        json={"version": 1, "status": "scheduled", "assignee_id": 1},
    )
    assert scheduled.status_code == 200, scheduled.text
    assert scheduled.json()["version"] == 2
    assert scheduled.json()["assignee"]["name"] == "林知远"

    started = seeded_client.patch(
        f"/api/work-orders/{order_id}",
        json={"version": 2, "status": "in_progress"},
    )
    assert started.status_code == 200, started.text

    completed = seeded_client.patch(
        f"/api/work-orders/{order_id}",
        json={"version": 3, "status": "done", "resolution": "已完成公开冒烟测试。"},
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "done"
    assert completed.json()["version"] == 4


def test_technicians_are_available_in_seeded_database(seeded_client):
    response = seeded_client.get("/api/technicians")
    assert response.status_code == 200
    technicians = response.json()
    assert len(technicians) == 6
    assert technicians[0]["name"] == "林知远"
    assert technicians[0]["team"] == "机电一组"


def test_missing_order_is_404(client):
    response = client.get("/api/work-orders/999999")
    assert response.status_code == 404
    assert response.json()["detail"] == "not_found"


def test_invalid_status_enum_and_naive_due_date_are_422(client):
    bad_status = client.get("/api/work-orders", params={"status": "archived"})
    assert bad_status.status_code == 422

    naive_due = client.post(
        "/api/work-orders",
        json={
            "title": "无时区时间",
            "customer": "测试客户",
            "site": "测试站点",
            "priority": 2,
            "due_at": "2027-03-01T09:00:00",
        },
    )
    assert naive_due.status_code == 422
