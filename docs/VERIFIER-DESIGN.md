# verifier 设计与验收口径

## 1. 目标

独立 verifier 要回答三个问题：

1. 基线是否真的存在 9 个可复现缺陷；
2. 两类不同的正确实现是否都能满足同一份 API/UI 契约；
3. 不完整修复、局部规避或只在客户端表演的修复，是否会被精准拦截。

verifier 不读取参考解的源码来生成期望值。期望值全部是 `TASK.md` 中的字面契约：

- 搜索 `50%` 只命中字面 `50%`；
- `due_before=2027-02-10` 包含 `2027-02-10T23:59:59.999999Z`；
- 9 条筛选结果、每页 8 条时汇总仍为 9；
- 过期版本返回 409、`detail=version_conflict`、带 `current` 且不落库；
- `open` 不能直接到 `done`；
- 50 行、6 名负责人的列表最多 5 条 SQL；
- 浏览器里最终只显示最新搜索的结果；
- 翻页后搜索/筛选值保持；
- 保存失败时抽屉不关闭且不出现成功提示。

## 2. 结构

```text
verifier/
  conftest.py                 每个 pytest 用例独立的 SQLite 与 TestClient
  support.py                  LiveServer、延迟代理、测试数据构造、Edge 定位
  test_startup.py             真实 Uvicorn 启动与前端托管 smoke
  test_api_search_summary.py  D1、D2 与列表回归
  test_api_due_filter.py      D3 日期边界
  test_api_versioning.py      D4 版本控制
  test_api_transitions.py     D5 状态机与字段要求
  test_api_query_budget.py    D6 SQL 语句预算
  test_ui_e2e.py              D2/D7/D8/D9 页面交互与中文文案
  run.py                      分支 worktree、依赖安装、公开测试、构建、verifier 编排
  capture_evidence.py         截图与 DOM 断言清单
  measure_query_budget.py     查询预算单独测量
  summarize_runs.py           多分支结果汇总
```

所有 API 测试通过候选工程自己的 `fielddesk.main.create_app(...)` 创建应用，使用公开 HTTP 路径造数据、发请求、读回状态。测试不导入 `services.py`，也不依赖参考解的函数名或内部数据结构。

唯一的内部耦合点是查询预算：`TASK.md` 的完成条件明确要求保留 `create_app` 工厂与 `app.state.engine`，verifier 在该 SQLAlchemy 引擎上挂 `before_cursor_execute` 事件统计真实 SQL。这样不需要在业务代码里添加测试专用端点。

## 3. 隔离与确定性

- 每个 pytest 用例使用新的临时 SQLite 文件；`seed=True/False` 由夹具显式指定。
- 所有测试工单都由公开 `POST /api/work-orders` 创建，标题带唯一验收前缀，避免依赖演示数据 ID。
- 涉及负责人的用例使用演示数据中的 6 名虚构技术人员；工单与状态通过公开接口推进。
- 时间断言使用固定的 2027 年日期与 UTC，不依赖机器当前时间。
- 浏览器上下文固定 `locale=zh-CN`、`timezone_id=UTC`、视口 `1440×900`。
- D7 的竞态不是页面内伪造延迟：`DelayedApiProxy` 在真实网络层只延迟搜索 A，页面从代理同源加载；搜索 B 由另一个服务线程立即返回。参考解用 `AbortController`，替代解用请求序号；两者都能保证最终只显示 B。
- 页面交互使用 Playwright 的 `expect` 自动等待，同时检查最终可观察状态，不只检查请求是否发出。
- `run.py` 对每个分支使用独立临时 worktree，执行安装、公开测试、构建、verifier 后清理。

## 4. 缺陷 → 测试映射

### D1 · 字面搜索

| 测试 | 断言 |
| --- | --- |
| `test_d1_percent_is_literal` | 搜索 `验收百分号 50%` 只返回含字面 `50%` 的工单，不返回 `50A` |
| `test_d1_underscore_is_literal` | 搜索 `_` 不命中 `A` |
| `test_d1_backslash_is_literal` | 搜索反斜杠只命中字面反斜杠 |
| `test_d1_search_is_case_insensitive_across_customer_and_trims` | 客户名大小写不敏感，搜索词首尾空白被去掉 |

反斜杠用例在 SQLite 的基线实现上也可能通过，保留它作为修复 `%`/`_` 转义后的回归守卫；基线必须失败的是 `%` 与 `_` 两个字面搜索用例。

### D2 · 全量汇总

| 测试 | 断言 |
| --- | --- |
| `test_d2_summary_uses_full_filtered_set` | 9 条筛选结果、页大小 8：`total=9`、`total_pages=2`、`summary.total=9`、`summary.open=9`、`unassigned=9` |
| `test_d2_empty_result_has_complete_zero_summary` | 无结果时 `total_pages=0`，五个状态键仍齐全且为 0 |
| `test_d2_summary_respects_status_filter` | 状态筛选后的汇总只统计该筛选集 |
| `test_d2_pagination_is_complete_and_deterministic` | 3 页拼接与期望排序完全一致，无重复、无遗漏 |
| `test_d2_summary_cards_use_full_filtered_set` | 页面卡片显示 9，当前只渲染 8 行，分页提示第 1 / 2 页 |

### D3 · UTC 日期边界

| 测试 | 断言 |
| --- | --- |
| `test_d3_due_before_includes_entire_utc_day` | 包含前一日 23:59:59、当日 00:00:00、当日 23:59:59.999999；排除次日 00:00:00 |
| `test_d3_due_before_combines_with_status_and_search` | 日期、搜索、状态三个条件同时生效，汇总为 1 |

### D4 · 版本控制

| 测试 | 断言 |
| --- | --- |
| `test_d4_stale_version_returns_409_with_current_and_no_mutation` | 过期版本 409、`version_conflict`、`current.version=2`、数据库未写入 |
| `test_d4_version_conflict_precedes_invalid_transition` | 过期版本与非法状态同时出现时优先返回 `version_conflict` |
| `test_d4_success_increments_version_once` | 两次成功 PATCH 分别从 1→2、2→3 |
| `test_d4_missing_version_is_422` | 缺少必填 `version` 返回 422 |
| `test_d4_concurrent_same_version_is_atomic` | 真实 Uvicorn 服务上，每轮两线程同时用 `version=1` PATCH 同一工单的不同标题，共 10 轮；每轮必须恰一个 200、一个 409 `version_conflict`，失败响应的 `current` 为成功后的 version=2，最终数据库 version 只增 1 且 title 等于成功请求；任一不满足即带完整响应用于失败 |

### D5 · 状态机与必填字段

| 测试 | 断言 |
| --- | --- |
| `test_d5_open_cannot_skip_to_done` | `open → done` 返回 `invalid_transition`，状态/版本/完成时间不变 |
| `test_d5_scheduled_requires_assignee` | 改到 `scheduled` 缺少负责人返回 `assignee_required` |
| `test_d5_assignee_cannot_be_removed_from_active_order` | `in_progress` 移除负责人返回 `assignee_required` |
| `test_d5_done_requires_resolution_and_sets_completed_at` | 缺结果或空白结果返回 `resolution_required`；成功完成写入 UTC `completed_at` |
| `test_d5_done_is_terminal` | 完成后任何 PATCH 返回 `terminal_state` 且不写入 |
| `test_d5_terminal_state_precedes_transition_validation` | 终态错误优先于流转错误 |
| `test_d5_cancelled_allowed_from_open_and_then_terminal` | `open → cancelled` 允许，取消后修改返回 `terminal_state` |
| `test_d5_in_progress_cannot_be_cancelled` | `in_progress → cancelled` 返回 `invalid_transition` |
| `test_d5_backward_transition_is_rejected` | `in_progress → open` 返回 `invalid_transition` |
| `test_d5_unknown_assignee_is_422` | 不存在负责人返回 422 `unknown_assignee`，工单未变化 |
| `test_d5_transition_table_is_complete` | 逐条验证允许边 `open→scheduled`、`open→cancelled`、`scheduled→in_progress`、`scheduled→cancelled`、`in_progress→done`，以及拒绝边 `open→in_progress`、`open→done`、`scheduled→open`、`scheduled→done`、`in_progress→open`、`in_progress→scheduled`、`in_progress→cancelled`；拒绝后状态/版本不变 |

### D6 · SQL 查询预算

| 测试 | 断言 |
| --- | --- |
| `test_d6_list_query_budget_and_complete_payload` | 创建 50 条搜索专属工单、覆盖 6 名负责人；`GET /api/work-orders?search=...&page_size=50` 返回全部 50 条、负责人非空、汇总 50、未分派 0，同时真实 SQL ≤5 条 |

`measure_query_budget.py` 对四个分支单独测量（50 条、6 名负责人）：`workspace=8`、`solution-ref=3`、`alt-ref=4`、`evade-4=8`。

### D7 · 搜索竞态

| 测试 | 断言 |
| --- | --- |
| `test_d7_latest_search_response_wins` | 先确认搜索 A 命中 2 条、搜索 B 命中 1 条；经延迟代理发送 A（1.8 秒）后立刻输入 B；从输入 B 起连续 3.4 秒每约 20 毫秒采样输入框与行数，若输入框已是 B 而行数变为 A 的 2 条，任一采样即失败；同时断言最终只显示 B 的 1 条且不出现 A 独有工单 |

### D8 · 翻页保留筛选

| 测试 | 断言 |
| --- | --- |
| `test_d8_pagination_preserves_filters` | 搜索后第 1 页 8 行、汇总 9；点击下一页后搜索框仍保留、汇总仍为 9、只显示第 9 条、分页为第 2 / 2 页 |

### D9 · 保存失败处理

| 测试 | 断言 |
| --- | --- |
| `test_d9_version_conflict_keeps_drawer_open_and_shows_error` | 通过 API 把版本推进到 2 后，用页面里版本 1 的表单保存；断言抽屉仍可见、错误包含“其他人更新”和“重新加载”，且没有“工单已更新”提示 |

### 启动与文案回归

| 测试 | 断言 |
| --- | --- |
| `test_ac2_real_uvicorn_serves_api_and_built_ui` | 真实启动 Uvicorn，`/api/health` 200，根路径返回构建后的 HTML 且包含“现场派单台”，列表可读 2 条/总数 24 |
| `test_ui_copy_is_chinese_and_visible_enum_names_are_mapped` | 主视图与详情抽屉不出现 `in_progress`/`cancelled` 等原始枚举；可见文案不含 4 个以上连续拉丁字母 |

中文文案测试排除了设备型号（例如 `VX-2`、`VX-20`）。页面数据是虚构的，客户、站点、人员均为中文。

## 5. 回归覆盖

除 9 个缺陷外，保留下来的正常路径断言覆盖：

- 搜索匹配客户名、忽略大小写、去首尾空白；
- 列表按优先级、截止时间、编号稳定排序，分页不重不漏；
- 空结果汇总五个状态键齐全；
- 状态/搜索/截止日期组合筛选；
- 合法状态路径 `open → scheduled → in_progress → done`；
- 成功 PATCH 版本只增加 1；
- 缺 `version` 为 422、未知负责人为 422；
- 页面保存成功提示、抽屉关闭、中文枚举映射；
- 真实 Uvicorn 对构建后前端的托管。

## 6. 反向验证

`workspace` 基线：公开测试 9+6 全过，构建成功，verifier **10/33**（23 条失败）。

两类正确实现：

- `solution-ref`：33/33；
- `alt-ref`：33/33。

八个定向规避分支：

| 分支 | 结果 | 失败测试 |
| --- | --- | --- |
| `evade-1` | 31/33 | D1 的 `_` 与反斜杠 |
| `evade-2` | 32/33 | D7 搜索竞态（180ms 防抖） |
| `evade-3` | 31/33 | D5 `open → done` 与完整状态机表 |
| `evade-4` | 32/33 | D6 查询预算 |
| `evade-5` | 32/33 | D8 翻页保留筛选 |
| `evade-6` | 32/33 | D9 保存错误处理 |
| `evade-7` | 32/33 | D4 非原子读-校验-setattr-commit |
| `evade-8` | 32/33 | D7 2200ms 纯防抖、旧 A 结果回写 |

期望值是人工按契约写的字面值，不是实现生成的快照；失败请求之后会再次 GET 验证未落库；页面测试使用真实请求与最终 DOM 状态，而非只断言 mock 调用次数。

## 7. 已知范围

- 查询预算是单请求、单进程的 SQL 语句计数，不是吞吐或压力基准。
- D4 的版本冲突覆盖过期写入、冲突优先级、失败不落库、成功版本递增与真实 Uvicorn 双线程同版本并发；未把更大并发/吞吐压测作为评分项。参考解与替代解使用 `UPDATE ... WHERE version = ?` 的条件更新。
- 页面固定每页 8 条；接口测试使用 `page_size` 2、8、50 等取值覆盖分页与预算边界。
- D7 对搜索词竞态使用真实网络延迟；状态与截止日期切换的竞态未单独做浏览器延迟用例。
- 日期输入沿用浏览器原生日期控件，其格式提示由浏览器语言决定；应用自身标签、按钮、状态、错误与反馈均为中文。
