import { STATUS_OPTIONS } from "../labels";
import type { WorkOrderStatus } from "../types";

interface FiltersProps {
  search: string;
  status: WorkOrderStatus | "";
  dueBefore: string;
  onSearchChange: (value: string) => void;
  onStatusChange: (value: WorkOrderStatus | "") => void;
  onDueBeforeChange: (value: string) => void;
  onReset: () => void;
}

export default function Filters({
  search,
  status,
  dueBefore,
  onSearchChange,
  onStatusChange,
  onDueBeforeChange,
  onReset,
}: FiltersProps) {
  return (
    <section className="filter-bar" aria-label="工单筛选">
      <label className="field search-field">
        <span>搜索</span>
        <input
          data-testid="search-input"
          type="search"
          value={search}
          maxLength={80}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="搜索标题、工单编号或客户"
        />
      </label>
      <label className="field">
        <span>状态</span>
        <select
          data-testid="status-filter"
          value={status}
          onChange={(event) =>
            onStatusChange(event.target.value as WorkOrderStatus | "")
          }
        >
          <option value="">全部状态</option>
          {STATUS_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        <span>截止日期（含当日，世界协调时）</span>
        <input
          data-testid="due-filter"
          type="date"
          value={dueBefore}
          onChange={(event) => onDueBeforeChange(event.target.value)}
        />
      </label>
      <button className="button button-ghost filter-reset" type="button" onClick={onReset}>
        重置筛选
      </button>
    </section>
  );
}
