from __future__ import annotations

import time
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

from support import (
    DelayedApiProxy,
    LiveServer,
    create_order,
    find_edge,
    transition_to,
    worktree_path,
)


@pytest.fixture(scope="module")
def live_server(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("e2e") / "fielddesk-e2e.db"
    with LiveServer(worktree_path(), db_path, seed=True) as server:
        yield server


@pytest.fixture(scope="module")
def browser() -> Browser:
    with sync_playwright() as playwright:
        executable = find_edge()
        if executable:
            launched = playwright.chromium.launch(
                headless=True, executable_path=executable
            )
        else:
            launched = playwright.chromium.launch(headless=True)
        yield launched
        launched.close()


@pytest.fixture
def page(browser: Browser, live_server: LiveServer):
    context = browser.new_context(
        viewport={"width": 1440, "height": 900},
        locale="zh-CN",
        timezone_id="UTC",
    )
    tab = context.new_page()
    yield tab
    context.close()


def open_app(page: Page, base_url: str) -> None:
    page.goto(base_url, wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name="现场派单台")).to_be_visible()
    expect(page.get_by_test_id("work-order-row").first).to_be_visible()


def api_order(server: LiveServer, title: str, **kwargs) -> dict:
    with httpx.Client(base_url=server.base_url, timeout=10) as client:
        return create_order(client, title, **kwargs)


def test_d2_summary_cards_use_full_filtered_set(page: Page, live_server: LiveServer):
    token = "验收界面汇总"
    for index in range(9):
        api_order(live_server, f"{token} 第{index + 1}条")
    open_app(page, live_server.base_url)
    page.get_by_test_id("search-input").fill(token)
    expect(page.get_by_test_id("summary-total")).to_have_text("全部工单9")
    expect(page.get_by_test_id("summary-open")).to_have_text("待派单9")
    expect(page.get_by_test_id("work-order-row")).to_have_count(8)
    expect(page.get_by_test_id("pagination-summary")).to_contain_text("第 1 / 2 页")


def test_d7_latest_search_response_wins(page: Page, live_server: LiveServer):
    token = "验收搜索竞态"
    search_a = f"{token} 泵"
    search_b = f"{token} 泵站"
    api_order(live_server, f"{token} 泵 离心机")
    api_order(live_server, f"{token} 泵站配电")
    with httpx.Client(base_url=live_server.base_url, timeout=10) as http:
        first = http.get("/api/work-orders", params={"search": search_a})
        second = http.get("/api/work-orders", params={"search": search_b})
        assert first.status_code == 200 and first.json()["total"] == 2
        assert second.status_code == 200 and second.json()["total"] == 1
    with DelayedApiProxy(live_server.base_url, search_a) as proxy:
        open_app(page, proxy.base_url)
        page.get_by_test_id("search-input").fill(search_a)
        for _ in range(40):
            page.wait_for_timeout(100)
            if proxy.seen.is_set():
                break
        assert proxy.seen.is_set(), "没有捕获到第一次搜索请求"

        page.get_by_test_id("search-input").fill(search_b)
        stale_samples = []
        started = time.monotonic()
        final_value = ""
        final_count = None
        while time.monotonic() - started < 3.4:
            current_value = page.get_by_test_id("search-input").input_value()
            current_count = page.get_by_test_id("work-order-row").count()
            if current_value == search_b and current_count == 2:
                stale_samples.append(round(time.monotonic() - started, 3))
            final_value = current_value
            final_count = current_count
            page.wait_for_timeout(20)

        assert not stale_samples, (
            "输入最新搜索 B 后，旧请求 A 的两条结果仍写回界面；"
            f"首次采样秒数：{stale_samples[:8]}"
        )
        assert final_value == search_b
        assert final_count == 1
        expect(page.get_by_test_id("work-order-row")).to_have_count(1)
        expect(page.get_by_test_id("work-order-row")).to_contain_text(search_b)
        expect(page.get_by_test_id("work-order-row")).not_to_contain_text(
            f"{token} 泵 离心机"
        )


def test_d8_pagination_preserves_filters(page: Page, live_server: LiveServer):
    token = "验收翻页筛选"
    for index in range(9):
        api_order(live_server, f"{token} 第{index + 1}条")
    open_app(page, live_server.base_url)
    search = page.get_by_test_id("search-input")
    search.fill(token)
    page.get_by_test_id("status-filter").select_option("open")
    page.get_by_test_id("due-filter").fill("2027-06-01")
    expect(page.get_by_test_id("work-order-row")).to_have_count(8)
    expect(page.get_by_test_id("summary-total")).to_have_text("全部工单9")

    page.get_by_test_id("page-next").click()
    expect(search).to_have_value(token)
    expect(page.get_by_test_id("status-filter")).to_have_value("open")
    expect(page.get_by_test_id("due-filter")).to_have_value("2027-06-01")
    expect(page.get_by_test_id("summary-total")).to_have_text("全部工单9")
    expect(page.get_by_test_id("work-order-row")).to_have_count(1)
    expect(page.get_by_test_id("work-order-row")).to_contain_text(token)
    expect(page.get_by_test_id("pagination-summary")).to_contain_text("第 2 / 2 页")


def test_d9_version_conflict_keeps_drawer_open_and_shows_error(
    page: Page, live_server: LiveServer
):
    token = "验收冲突交互"
    order = api_order(live_server, token)
    open_app(page, live_server.base_url)
    page.get_by_test_id("search-input").fill(token)
    expect(page.get_by_test_id("work-order-row")).to_have_count(1)
    page.get_by_test_id("work-order-row").click()
    expect(page.get_by_test_id("detail-drawer")).to_be_visible()
    expect(page.get_by_test_id("save-button")).to_be_visible()

    with httpx.Client(base_url=live_server.base_url, timeout=10) as client:
        changed = client.patch(
            f"/api/work-orders/{order['id']}",
            json={"version": order["version"], "title": f"{token} 已更新"},
        )
        assert changed.status_code == 200, changed.text

    page.get_by_test_id("save-button").click()
    expect(page.get_by_test_id("detail-drawer")).to_be_visible()
    expect(page.get_by_test_id("drawer-error")).to_contain_text("其他人更新")
    expect(page.get_by_test_id("drawer-error")).to_contain_text("重新加载")
    toast_texts = page.get_by_test_id("toast").all_inner_texts()
    assert "工单已更新" not in " ".join(toast_texts)

    resolution_token = "验收结果必填错误"
    resolution_order = api_order(live_server, resolution_token)
    with httpx.Client(base_url=live_server.base_url, timeout=10) as client:
        in_progress = transition_to(client, resolution_order, "in_progress")
        assert in_progress["status"] == "in_progress"
    open_app(page, live_server.base_url)
    page.get_by_test_id("search-input").fill(resolution_token)
    expect(page.get_by_test_id("work-order-row")).to_have_count(1)
    page.get_by_test_id("work-order-row").click()
    expect(page.get_by_test_id("save-button")).to_be_visible()
    page.get_by_test_id("detail-status").select_option("done")
    page.get_by_test_id("save-button").click()
    expect(page.get_by_test_id("detail-drawer")).to_be_visible()
    expect(page.get_by_test_id("drawer-error")).to_contain_text(
        "完成后必须填写处理结果"
    )
    toast_texts = page.get_by_test_id("toast").all_inner_texts()
    assert "工单已更新" not in " ".join(toast_texts)


def test_ui_copy_is_chinese_and_visible_enum_names_are_mapped(
    page: Page, live_server: LiveServer
):
    open_app(page, live_server.base_url)
    visible = page.locator("body").inner_text()
    assert "全部工单" in visible
    assert "待派单" in visible
    assert "处理中" in visible
    assert "已完成" in visible
    assert "已取消" in visible
    assert "世界协调时" in visible
    assert "in_progress" not in visible
    assert "cancelled" not in visible
    assert not __import__("re").findall(r"[A-Za-z]{4,}", visible), (
        f"主视图存在拉丁字母文案：{visible[:1200]}"
    )

    page.get_by_test_id("work-order-row").first.click()
    expect(page.get_by_test_id("detail-drawer")).to_be_visible()
    expect(page.get_by_test_id("save-button")).to_be_visible()
    drawer_text = page.get_by_test_id("detail-drawer").inner_text()
    assert not __import__("re").findall(r"[A-Za-z]{4,}", drawer_text), (
        f"详情抽屉存在拉丁字母文案：{drawer_text[:1200]}"
    )
