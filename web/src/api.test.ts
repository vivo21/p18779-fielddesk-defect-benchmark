import { buildQuery } from "./api";

describe("工单查询参数", () => {
  it("保留筛选并写入分页", () => {
    const query = buildQuery({
      search: "  冷却水泵  ",
      status: "open",
      due_before: "2027-02-10",
      page: 2,
      page_size: 8,
    });
    const params = new URLSearchParams(query);
    expect(params.get("search")).toBe("冷却水泵");
    expect(params.get("status")).toBe("open");
    expect(params.get("due_before")).toBe("2027-02-10");
    expect(params.get("page")).toBe("2");
    expect(params.get("page_size")).toBe("8");
  });

  it("空白搜索不发送", () => {
    const params = new URLSearchParams(
      buildQuery({ search: "   ", page: 1, page_size: 8 }),
    );
    expect(params.has("search")).toBe(false);
    expect(params.has("status")).toBe(false);
    expect(params.has("due_before")).toBe(false);
  });
});
