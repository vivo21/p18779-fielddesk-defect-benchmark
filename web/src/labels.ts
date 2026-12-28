import type { Priority, WorkOrderStatus } from "./types";

export const STATUS_LABELS: Record<WorkOrderStatus, string> = {
  open: "待派单",
  scheduled: "已排期",
  in_progress: "处理中",
  done: "已完成",
  cancelled: "已取消",
};

export const PRIORITY_LABELS: Record<Priority, string> = {
  1: "低",
  2: "普通",
  3: "高",
  4: "紧急",
};

export const STATUS_OPTIONS = (
  Object.keys(STATUS_LABELS) as WorkOrderStatus[]
).map((value) => ({ value, label: STATUS_LABELS[value] }));

export const PRIORITY_OPTIONS = ([4, 3, 2, 1] as Priority[]).map((value) => ({
  value,
  label: PRIORITY_LABELS[value],
}));

export const ERROR_MESSAGES: Record<string, string> = {
  version_conflict: "工单已被其他人更新，请重新加载后再试。",
  invalid_transition: "当前状态不允许这样流转，请按“待派单→已排期→处理中→已完成”的顺序操作。",
  assignee_required: "请先选择负责人。",
  resolution_required: "完成后必须填写处理结果。",
  terminal_state: "已完成或已取消的工单不能再修改。",
  unknown_assignee: "所选负责人不存在或已停用。",
  not_found: "工单不存在或已被删除。",
};

export const GENERIC_ERROR = "保存失败，请稍后重试。";
export const LOAD_ERROR = "工单加载失败，请稍后重试。";

export function errorMessage(code: string): string {
  return ERROR_MESSAGES[code] ?? GENERIC_ERROR;
}

function pad(value: number): string {
  return String(value).padStart(2, "0");
}

export function formatDateTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }
  return `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}-${pad(
    date.getUTCDate(),
  )} ${pad(date.getUTCHours())}:${pad(date.getUTCMinutes())}`;
}
