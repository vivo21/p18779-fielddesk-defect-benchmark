import { useEffect, useState } from "react";
import {
  ApiError,
  fetchTechnicians,
  fetchWorkOrder,
  patchWorkOrder,
} from "../api";
import {
  errorMessage,
  formatDateTime,
  GENERIC_ERROR,
  LOAD_ERROR,
  PRIORITY_LABELS,
  STATUS_LABELS,
  STATUS_OPTIONS,
} from "../labels";
import type {
  Technician,
  WorkOrder,
  WorkOrderStatus,
} from "../types";

interface WorkOrderDrawerProps {
  orderId: number | null;
  onClose: () => void;
  onSaved: (updated: WorkOrder) => void;
}

export default function WorkOrderDrawer({
  orderId,
  onClose,
  onSaved,
}: WorkOrderDrawerProps) {
  const [detail, setDetail] = useState<WorkOrder | null>(null);
  const [technicians, setTechnicians] = useState<Technician[]>([]);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [saveError, setSaveError] = useState("");
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState<WorkOrderStatus>("open");
  const [assigneeId, setAssigneeId] = useState<string>("");
  const [resolution, setResolution] = useState("");

  function applyDetail(order: WorkOrder) {
    setDetail(order);
    setStatus(order.status);
    setAssigneeId(order.assignee_id === null ? "" : String(order.assignee_id));
    setResolution(order.resolution ?? "");
  }

  useEffect(() => {
    if (orderId === null) {
      setDetail(null);
      return;
    }
    let active = true;
    setLoading(true);
    setLoadError("");
    setSaveError("");
    Promise.all([fetchWorkOrder(orderId), fetchTechnicians()])
      .then(([order, people]) => {
        if (!active) {
          return;
        }
        setTechnicians(people);
        applyDetail(order);
        setLoading(false);
      })
      .catch(() => {
        if (!active) {
          return;
        }
        setLoadError(LOAD_ERROR);
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [orderId]);

  useEffect(() => {
    if (orderId === null) {
      return;
    }
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [orderId, onClose]);

  if (orderId === null) {
    return null;
  }

  async function handleSave() {
    if (!detail) {
      return;
    }
    setSaving(true);
    setSaveError("");
    try {
      const updated = await patchWorkOrder(detail.id, {
        version: detail.version,
        status,
        assignee_id: assigneeId === "" ? null : Number(assigneeId),
        resolution: resolution.trim() === "" ? null : resolution,
      });
      setSaving(false);
      onSaved(updated);
    } catch (error) {
      setSaving(false);
      if (error instanceof ApiError) {
        setSaveError(errorMessage(error.detail));
        if (error.status === 409) {
          try {
            const latest = await fetchWorkOrder(detail.id);
            applyDetail(latest);
          } catch {
            setSaveError(errorMessage("not_found"));
          }
        }
      } else {
        setSaveError(GENERIC_ERROR);
      }
    }
  }

  return (
    <div className="drawer-layer">
      <button
        className="drawer-backdrop"
        type="button"
        aria-label="关闭工单详情"
        onClick={onClose}
      />
      <aside
        className="drawer"
        data-testid="detail-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="drawer-title"
      >
        <header className="drawer-header">
          <div>
            <p className="eyebrow">工单详情</p>
            <h2 id="drawer-title">{detail?.reference ?? "正在读取"}</h2>
          </div>
          <button className="icon-button" type="button" aria-label="关闭" onClick={onClose}>
            ×
          </button>
        </header>
        <div className="drawer-body">
          {loading && (
            <div className="state-box" data-testid="drawer-loading">
              <span className="spinner" aria-hidden="true" />
              <p>正在读取工单…</p>
            </div>
          )}
          {loadError && (
            <div className="inline-error" role="alert">
              {loadError}
            </div>
          )}
          {detail && !loading && (
            <>
              <section className="detail-summary">
                <h3>{detail.title}</h3>
                <p className="detail-description">{detail.description || "暂无补充说明。"}</p>
                <dl className="detail-grid">
                  <div>
                    <dt>客户</dt>
                    <dd>{detail.customer}</dd>
                  </div>
                  <div>
                    <dt>站点</dt>
                    <dd>{detail.site}</dd>
                  </div>
                  <div>
                    <dt>优先级</dt>
                    <dd>{PRIORITY_LABELS[detail.priority]}</dd>
                  </div>
                  <div>
                    <dt>当前版本</dt>
                    <dd>第 {detail.version} 版</dd>
                  </div>
                  <div>
                    <dt>截止时间</dt>
                    <dd>{formatDateTime(detail.due_at)}（世界协调时）</dd>
                  </div>
                  <div>
                    <dt>创建时间</dt>
                    <dd>{formatDateTime(detail.created_at)}（世界协调时）</dd>
                  </div>
                </dl>
              </section>
              <section className="detail-form" aria-label="修改工单">
                {saveError && (
                  <div className="inline-error" data-testid="drawer-error" role="alert">
                    {saveError}
                  </div>
                )}
                <label className="field">
                  <span>状态</span>
                  <select
                    data-testid="detail-status"
                    value={status}
                    onChange={(event) =>
                      setStatus(event.target.value as WorkOrderStatus)
                    }
                  >
                    {STATUS_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>负责人</span>
                  <select
                    data-testid="detail-assignee"
                    value={assigneeId}
                    onChange={(event) => setAssigneeId(event.target.value)}
                  >
                    <option value="">未分派</option>
                    {technicians.map((technician) => (
                      <option key={technician.id} value={technician.id}>
                        {technician.name}（{technician.team}）
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>处理结果</span>
                  <textarea
                    data-testid="resolution-input"
                    rows={4}
                    maxLength={4000}
                    value={resolution}
                    onChange={(event) => setResolution(event.target.value)}
                    placeholder="完成工单时填写处理过程与结果"
                  />
                </label>
                <p className="form-hint">
                  当前状态：{detail && STATUS_LABELS[detail.status]}。状态流转需要负责人，完成时还需要处理结果。
                </p>
                <div className="drawer-actions">
                  <button className="button button-ghost" type="button" onClick={onClose}>
                    关闭
                  </button>
                  <button
                    className="button button-primary"
                    data-testid="save-button"
                    type="button"
                    disabled={saving}
                    onClick={handleSave}
                  >
                    {saving ? "正在保存…" : "保存修改"}
                  </button>
                </div>
              </section>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}
