import { STATUS_LABELS } from "../labels";
import type { Summary, WorkOrderStatus } from "../types";

const STATUS_ORDER: WorkOrderStatus[] = [
  "open",
  "scheduled",
  "in_progress",
  "done",
  "cancelled",
];

interface SummaryCardsProps {
  summary: Summary;
}

export default function SummaryCards({ summary }: SummaryCardsProps) {
  return (
    <section className="summary-grid" aria-label="工单汇总">
      <article className="summary-card summary-card-total" data-testid="summary-total">
        <span className="summary-label">全部工单</span>
        <strong className="summary-value">{summary.total}</strong>
      </article>
      {STATUS_ORDER.map((status) => (
        <article
          key={status}
          className={`summary-card summary-card-${status}`}
          data-testid={`summary-${status}`}
        >
          <span className="summary-label">{STATUS_LABELS[status]}</span>
          <strong className="summary-value">{summary.by_status[status] ?? 0}</strong>
        </article>
      ))}
      <article className="summary-card summary-card-unassigned" data-testid="summary-unassigned">
        <span className="summary-label">未分派</span>
        <strong className="summary-value">{summary.unassigned}</strong>
      </article>
    </section>
  );
}
