import { formatDateTime, PRIORITY_LABELS, STATUS_LABELS } from "../labels";
import type { WorkOrder } from "../types";

interface WorkOrderTableProps {
  orders: WorkOrder[];
  loading: boolean;
  error: string;
  onOpen: (order: WorkOrder) => void;
}

export default function WorkOrderTable({
  orders,
  loading,
  error,
  onOpen,
}: WorkOrderTableProps) {
  if (error) {
    return (
      <div className="state-box state-error" data-testid="error-state" role="alert">
        <strong>暂时无法加载工单</strong>
        <p>{error}</p>
        <button className="button button-primary" type="button" onClick={() => window.location.reload()}>
          重新加载
        </button>
      </div>
    );
  }
  if (loading && orders.length === 0) {
    return (
      <div className="state-box" data-testid="loading-state" role="status">
        <span className="spinner" aria-hidden="true" />
        <p>正在加载工单…</p>
      </div>
    );
  }
  if (orders.length === 0) {
    return (
      <div className="state-box" data-testid="empty-state">
        <strong>没有符合条件的工单</strong>
        <p>可以尝试调整搜索内容、状态或截止日期。</p>
      </div>
    );
  }
  return (
    <div className="table-wrap" aria-busy={loading}>
      <table className="order-table">
        <thead>
          <tr>
            <th>工单</th>
            <th>标题</th>
            <th>客户 / 站点</th>
            <th>优先级</th>
            <th>状态</th>
            <th>负责人</th>
            <th>截止时间（世界协调时）</th>
            <th>版本</th>
            <th aria-label="操作" />
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => (
            <tr
              key={order.id}
              data-testid="work-order-row"
              data-order-id={order.id}
              onClick={() => onOpen(order)}
            >
              <td className="reference-cell">{order.reference}</td>
              <td className="title-cell">
                <button
                  className="row-title"
                  type="button"
                  onClick={(event) => {
                    event.stopPropagation();
                    onOpen(order);
                  }}
                >
                  {order.title}
                </button>
              </td>
              <td>
                <span className="cell-primary">{order.customer}</span>
                <span className="cell-secondary">{order.site}</span>
              </td>
              <td>
                <span className={`priority-chip priority-${order.priority}`}>
                  {PRIORITY_LABELS[order.priority]}
                </span>
              </td>
              <td>
                <span className={`status-badge status-${order.status}`}>
                  {STATUS_LABELS[order.status]}
                </span>
              </td>
              <td>{order.assignee?.name ?? "未分派"}</td>
              <td className="nowrap">{formatDateTime(order.due_at)}</td>
              <td className="version-cell">第 {order.version} 版</td>
              <td>
                <button
                  className="button button-small"
                  type="button"
                  onClick={(event) => {
                    event.stopPropagation();
                    onOpen(order);
                  }}
                >
                  查看
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
