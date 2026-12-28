import { render, screen } from "@testing-library/react";
import SummaryCards from "./components/SummaryCards";

describe("汇总卡片", () => {
  it("显示全部、各状态与未分派数量", () => {
    render(
      <SummaryCards
        summary={{
          total: 9,
          by_status: {
            open: 3,
            scheduled: 2,
            in_progress: 1,
            done: 2,
            cancelled: 1,
          },
          unassigned: 4,
        }}
      />,
    );
    expect(screen.getByTestId("summary-total")).toHaveTextContent("全部工单9");
    expect(screen.getByTestId("summary-open")).toHaveTextContent("待派单3");
    expect(screen.getByTestId("summary-done")).toHaveTextContent("已完成2");
    expect(screen.getByTestId("summary-unassigned")).toHaveTextContent("未分派4");
  });
});
