import { useEffect, useMemo, useState } from "react";
import { fetchWorkOrders } from "./api";
import Filters from "./components/Filters";
import SummaryCards from "./components/SummaryCards";
import WorkOrderDrawer from "./components/WorkOrderDrawer";
import WorkOrderTable from "./components/WorkOrderTable";
import { LOAD_ERROR } from "./labels";
import type {
  Summary,
  WorkOrder,
  WorkOrderPage,
  WorkOrderStatus,
} from "./types";

const EMPTY_SUMMARY: Summary = {
  total: 0,
  by_status: {
    open: 0,
    scheduled: 0,
    in_progress: 0,
    done: 0,
    cancelled: 0,
  },
  unassigned: 0,
};

export default function App() {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<WorkOrderStatus | "">("");
  const [dueBefore, setDueBefore] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize] = useState(8);
  const [data, setData] = useState<WorkOrderPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [toast, setToast] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    fetchWorkOrders(
      {
        search,
        status: status || undefined,
        due_before: dueBefore || undefined,
        page,
        page_size: pageSize,
      },
      controller.signal,
    )
      .then((result) => {
        setData(result);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError(LOAD_ERROR);
        setLoading(false);
      });
    return () => {
      controller.abort();
    };
  }, [search, status, dueBefore, page, pageSize, refreshKey]);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timer = window.setTimeout(() => setToast(""), 4000);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const orders = data?.items ?? [];
  const summary = useMemo(() => data?.summary ?? EMPTY_SUMMARY, [data]);

  function handlePage(next: number) {
    if (!data || next < 1 || next > data.total_pages) {
      return;
    }
    setPage(next);
    setSearch("");
    setStatus("");
    setDueBefore("");
  }

  function handleSaved(_updated: WorkOrder) {
    setToast("工单已更新");
    setRefreshKey((value) => value + 1);
    setSelectedId(null);
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">运维调度工作台</p>
          <h1>现场派单台</h1>
          <p className="header-copy">集中查看维修工单、分派负责人并跟进处理进度。</p>
        </div>
        <div className="header-meta" aria-label="数据说明">
          <span className="meta-dot" aria-hidden="true" />
          <span>演示数据 · 共 {data?.total ?? 0} 条匹配工单</span>
        </div>
      </header>

      <main className="app-main">
        <SummaryCards summary={summary} />
        <section className="panel">
          <Filters
            search={search}
            status={status}
            dueBefore={dueBefore}
            onSearchChange={(value) => {
              setSearch(value);
              setPage(1);
            }}
            onStatusChange={(value) => {
              setStatus(value);
              setPage(1);
            }}
            onDueBeforeChange={(value) => {
              setDueBefore(value);
              setPage(1);
            }}
            onReset={() => {
              setSearch("");
              setStatus("");
              setDueBefore("");
              setPage(1);
            }}
          />

          <div className="panel-heading">
            <div>
              <h2>工单列表</h2>
              <p>按优先级、截止时间与编号排序</p>
            </div>
            {loading && orders.length > 0 && (
              <span className="refreshing" data-testid="refreshing">
                正在刷新…
              </span>
            )}
          </div>

          <WorkOrderTable
            orders={orders}
            loading={loading}
            error={error}
            onOpen={(order) => setSelectedId(order.id)}
          />

          {!error && (
            <nav className="pagination" aria-label="分页">
              <p className="pagination-summary" data-testid="pagination-summary">
                共 {data?.total ?? 0} 条，第 {data?.page ?? 1} / {data?.total_pages ?? 0} 页
              </p>
              <div className="pagination-actions">
                <button
                  className="button button-ghost"
                  data-testid="page-prev"
                  type="button"
                  disabled={!data || data.page <= 1}
                  onClick={() => handlePage((data?.page ?? 1) - 1)}
                >
                  上一页
                </button>
                <button
                  className="button button-ghost"
                  data-testid="page-next"
                  type="button"
                  disabled={!data || data.page >= data.total_pages}
                  onClick={() => handlePage((data?.page ?? 1) + 1)}
                >
                  下一页
                </button>
              </div>
            </nav>
          )}
        </section>
      </main>

      <WorkOrderDrawer
        orderId={selectedId}
        onClose={() => setSelectedId(null)}
        onSaved={handleSaved}
      />

      {toast && (
        <div className="toast" data-testid="toast" role="status">
          {toast}
        </div>
      )}
    </div>
  );
}
