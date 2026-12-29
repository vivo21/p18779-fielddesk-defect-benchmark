from __future__ import annotations

from sqlalchemy import event

from support import create_order


def test_d6_list_query_budget_and_complete_payload(seeded_client):
    token = "验收查询预算"
    created_ids = []
    for index in range(50):
        order = create_order(
            seeded_client,
            f"{token} 第{index + 1:02d}条",
            assignee_id=(index % 6) + 1,
        )
        created_ids.append(order["id"])

    engine = seeded_client.app.state.engine
    statements: list[str] = []

    def before_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        response = seeded_client.get(
            "/api/work-orders",
            params={"search": token, "page_size": 50, "page": 1},
        )
        count = len(statements)
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 50
    assert payload["total_pages"] == 1
    assert len(payload["items"]) == 50
    assert {item["id"] for item in payload["items"]} == set(created_ids)
    assert all(item["assignee"] is not None for item in payload["items"])
    assert payload["summary"]["total"] == 50
    assert payload["summary"]["unassigned"] == 0
    assert count <= 5, (
        f"GET /api/work-orders 执行了 {count} 条 SQL，超过 5 条预算。"
        f"捕获语句：{statements}"
    )
