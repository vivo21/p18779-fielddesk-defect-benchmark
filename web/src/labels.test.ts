import {
  errorMessage,
  formatDateTime,
  PRIORITY_LABELS,
  STATUS_LABELS,
} from "./labels";
import type { Priority, WorkOrderStatus } from "./types";

describe("中文标签", () => {
  it("五种状态都有唯一中文标签", () => {
    const values: WorkOrderStatus[] = [
      "open",
      "scheduled",
      "in_progress",
      "done",
      "cancelled",
    ];
    expect(values.map((value) => STATUS_LABELS[value])).toEqual([
      "待派单",
      "已排期",
      "处理中",
      "已完成",
      "已取消",
    ]);
    for (const label of Object.values(STATUS_LABELS)) {
      expect(label).not.toMatch(/[A-Za-z]/);
    }
  });

  it("四档优先级与错误提示使用中文", () => {
    const priorities: Priority[] = [1, 2, 3, 4];
    expect(priorities.map((value) => PRIORITY_LABELS[value])).toEqual([
      "低",
      "普通",
      "高",
      "紧急",
    ]);
    expect(errorMessage("version_conflict")).toContain("其他人更新");
    expect(errorMessage("未知错误码")).toBe("保存失败，请稍后重试。");
  });

  it("截止时间按世界协调时格式化", () => {
    expect(formatDateTime("2027-02-03T09:05:00Z")).toBe("2027-02-03 09:05");
  });
});
