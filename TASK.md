# FieldDesk 现场派单台：缺陷修复任务

## 一、背景

FieldDesk 是一个面向运维调度团队的现场派单台。调度员可以在同一页面查看维修工单、按状态与截止日期筛选、翻页浏览、打开详情抽屉，并修改负责人、状态与处理结果。

项目已经可以启动，公开冒烟测试也全部通过。但用户在真实使用中报告了 9 个问题，分布在 FastAPI 查询、领域校验、并发版本控制、SQL 查询预算，以及 React 的异步请求与错误处理中。

你的任务是在保留现有 API 契约、中文界面文案、数据属性钩子与演示数据的前提下，修复以下 9 个缺陷，并让独立 verifier 与公开测试全部通过。

## 二、技术栈与运行环境

- 后端：Python 3.10+，FastAPI 0.115.14，Pydantic 2.11.7，SQLAlchemy 2.0.41，Uvicorn 0.35.0，SQLite。
- 前端：Node.js 20+，React 18.3.1，TypeScript 5.7.2，Vite 5.4.14，Vitest 2.1.9。
- 包管理：`web/` 使用 pnpm，锁文件为 `pnpm-lock.yaml`。
- 测试：pytest 8.4.1；数据库使用本地 SQLite 文件，无需外部服务。

### 启动后端

在仓库根目录执行：

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
.venv\Scripts\python -m pytest backend\tests -q
.venv\Scripts\python -m uvicorn fielddesk.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

应用首次启动会自动建表并写入 24 条虚构演示工单。数据库默认位于 `data/fielddesk.db`。可用环境变量 `FIELDDESK_DB_PATH` 或 `FIELDDESK_DATABASE_URL` 指定其他数据库；`FIELDDESK_SEED=0` 可关闭演示数据写入。

### 启动前端

```text
cd web
pnpm install --frozen-lockfile
pnpm test
pnpm build
```

开发模式执行 `pnpm dev`，Vite 会把 `/api` 代理到 `http://127.0.0.1:8000`。构建后的 `web/dist` 会由 FastAPI 在同一端口托管，访问 `http://127.0.0.1:8000/` 即可看到完整页面。

### 测试

- 后端公开测试：`pytest backend/tests -q`，共 9 条。
- 前端公开测试：`cd web && pnpm test`，共 6 条。
- 构建：`cd web && pnpm build`。

## 三、现有 API 契约

所有时间字段使用 UTC 的 ISO 8601 格式输出，末尾带 `Z`；写入时 `due_at` 必须携带时区信息，否则返回 422。

### 1. 查询工单

`GET /api/work-orders`

查询参数：

| 参数 | 说明 |
| --- | --- |
| `search` | 可选，最长 80 字符；去掉首尾空白后，对标题、工单编号、客户名做不区分大小写的字面子串匹配 |
| `status` | 可选，`open`、`scheduled`、`in_progress`、`done`、`cancelled` 之一 |
| `due_before` | 可选，`YYYY-MM-DD`；按 UTC 日历日筛选，包含该日全天 |
| `page` | 从 1 开始，默认 1 |
| `page_size` | 1–50，默认 8 |

排序固定为：优先级从高到低（4→1），截止时间从早到晚，最后按编号从小到大。分页必须使用同一排序，不能因为翻页而重复或遗漏。

响应结构：

```json
{
  "items": [],
  "page": 1,
  "page_size": 8,
  "total": 0,
  "total_pages": 0,
  "summary": {
    "total": 0,
    "by_status": {
      "open": 0,
      "scheduled": 0,
      "in_progress": 0,
      "done": 0,
      "cancelled": 0
    },
    "unassigned": 0
  }
}
```

`summary` 描述的是**当前筛选条件下的全部工单**，不是当前页。`total_pages` 在无结果时为 0。

### 2. 新建与读取工单

`POST /api/work-orders`

请求体字段：`title`、`description`、`customer`、`site`、`priority`（1–4）、`due_at`、`assignee_id`（可选）。新建后的状态固定为 `open`，版本固定为 1，工单编号自动生成。

`GET /api/work-orders/{id}` 返回单个工单；不存在时返回 404，响应体为 `{"detail":"not_found"}`。

`GET /api/technicians` 返回可用负责人列表，字段为 `id`、`name`、`team`、`active`。

### 3. 修改工单

`PATCH /api/work-orders/{id}`

请求体必须包含 `version`；还可以包含 `title`、`description`、`customer`、`site`、`priority`、`due_at`、`assignee_id`、`status`、`resolution`。

成功时版本号恰好增加 1，返回更新后的完整工单。

业务错误统一返回 JSON，`detail` 为下列稳定错误码：

| 状态码 | `detail` | 含义 |
| --- | --- | --- |
| 409 | `version_conflict` | 请求携带的版本号已经过期；响应还要带 `current` 字段，内容为当前最新工单 |
| 409 | `invalid_transition` | 不允许的状态流转 |
| 409 | `assignee_required` | 结果状态需要负责人但未提供 |
| 409 | `resolution_required` | 流转到 `done` 时未提供非空处理结果 |
| 409 | `terminal_state` | 已完成或已取消的工单被再次修改 |
| 422 | `unknown_assignee` | 负责人不存在或已停用 |
| 404 | `not_found` | 工单不存在 |

状态流转规则：

| 当前状态 | 允许流转到 |
| --- | --- |
| `open` | `scheduled`、`cancelled` |
| `scheduled` | `in_progress`、`cancelled` |
| `in_progress` | `done` |
| `done` | 终态，任何修改均返回 `terminal_state` |
| `cancelled` | 终态，任何修改均返回 `terminal_state` |

状态保持不变时允许修改其他字段。结果状态为 `scheduled`、`in_progress` 或 `done` 时，必须存在有效负责人。结果状态为 `done` 时，处理结果去空白后必须非空，并由服务端写入 `completed_at`（UTC）。版本冲突必须优先于其他业务校验，且失败请求不能写入任何数据。

## 四、需要修复的 9 个缺陷

### D1 搜索把通配符当成语法

复现：搜索 `50%` 时会匹配到所有工单，而不是只匹配标题中含字面 `50%` 的工单；搜索 `夜班_` 时会匹配到 `夜班A`。

期望：`search` 对标题、工单编号、客户名做字面子串匹配，`%`、`_`、反斜杠都按普通字符处理；仍然不区分大小写，并先去掉首尾空白。

### D2 汇总卡片只统计当前页

复现：筛选到 9 条、每页 8 条时，顶部“全部工单”显示 8，各状态数量也只覆盖当前页。

期望：`summary.total`、`summary.by_status`、`summary.unassigned` 都基于当前筛选条件下的全量结果。`by_status` 始终包含五个状态键，即使值为 0。

### D3 截止日期筛选漏掉当天

复现：工单截止时间为 `2027-02-10T08:00:00Z`，请求 `due_before=2027-02-10`，结果中不包含该工单。

期望：`due_before=YYYY-MM-DD` 按 UTC 日历日闭合筛选，包含该日 `00:00:00` 到 `23:59:59.999999` 的全部工单，排除下一日的工单。

### D4 版本冲突被静默覆盖

复现：先读取版本 1 的工单，另一个请求把它改成版本 2；再用版本 1 提交修改，接口仍返回成功并写成版本 3。

期望：版本不匹配时返回 409，响应包含 `detail: "version_conflict"` 与 `current` 最新工单；数据库不得发生变化。只有当前版本匹配才提交，成功一次版本号只增加 1。

### D5 非法状态流转与终态修改被放行

复现：`open` 工单可以直接改成 `done`，没有负责人也能改成 `scheduled`，`done` 工单仍可继续修改。

期望：按第三节的流转表校验，并校验负责人与处理结果；`done` 时写入 `completed_at`；失败返回对应错误码，且不修改数据。

### D6 列表接口存在 N+1 查询

复现：请求 `GET /api/work-orders?page_size=50` 时，渲染负责人会为每一行额外查询一次 `technicians`。

期望：`GET /api/work-orders` 每次请求最多执行 5 条 SQL 语句（`page_size` 不超过 50），包含总数、汇总、分页数据和负责人关联加载。查询预算用 SQLAlchemy 引擎实际执行的 SQL 语句计数，不能通过删减汇总字段或返回不完整数据来满足。

### D7 搜索竞态导致旧结果覆盖新结果

复现：输入 `泵` 后立刻补全为 `泵站`；如果前一个请求更慢，页面最终显示的是 `泵` 的结果，而搜索框里写着 `泵站`。

期望：同一页面只接受最新一次筛选请求的结果。旧请求可以取消，也可以用请求序号丢弃，但界面状态必须与当前筛选条件一致。

### D8 翻页会清空筛选条件

复现：搜索某个站点后点击“下一页”，搜索框、状态和截止日期都被清空，页面回到默认列表。

期望：翻页只改变 `page`，保留 `search`、`status`、`due_before`；筛选条件变化时才回到第 1 页。

### D9 保存失败被显示成成功

复现：过期版本或非法状态导致 PATCH 返回 409，抽屉却关闭，并出现“工单已更新”提示。

期望：PATCH 失败时抽屉保持打开，在 `drawer-error` 中显示中文错误；不能出现成功提示。`version_conflict` 的提示要包含“工单已被其他人更新，请重新加载后再试。”。其余错误码按 `web/src/labels.ts` 中的中文映射显示。

## 五、界面与验收钩子

界面文案为简体中文。状态枚举在 API 中保持英文编码，在页面上一律通过 `STATUS_LABELS` 转成中文；优先级、按钮、空态、加载态、错误提示也同样使用中文。

请保留以下 `data-testid`，独立 verifier 会用它们检查交互：

- 汇总：`summary-total`、`summary-open`、`summary-scheduled`、`summary-in_progress`、`summary-done`、`summary-cancelled`、`summary-unassigned`
- 筛选与分页：`search-input`、`status-filter`、`due-filter`、`work-order-row`、`pagination-summary`、`page-prev`、`page-next`
- 详情抽屉：`detail-drawer`、`detail-status`、`detail-assignee`、`resolution-input`、`save-button`、`drawer-error`
- 反馈：`toast`、`empty-state`、`error-state`

页面固定每页 8 条。详情抽屉打开后从接口读取最新工单；保存时提交当前版本号。

## 六、完成条件

1. 上述 9 个缺陷全部修复，页面与服务端行为一致。
2. `pytest backend/tests -q` 全部通过。
3. `cd web && pnpm test` 全部通过。
4. `cd web && pnpm build` 成功。
5. 独立 verifier 在基线实现上失败，在参考实现与另一种正确实现上通过，在不完整或规避实现上失败。
6. 保持公开测试、演示数据、接口字段、中文文案与 `data-testid` 兼容。
7. 独立 verifier 通过 `fielddesk.main.create_app(database_url=None, *, seed=None, static_dir=None)` 启动应用，并通过 `app.state.engine` 统计真实 SQL 语句。请保持这个工厂接口、数据库引擎状态与模块路径可导入。

## 七、范围

本次修改范围是 `backend/fielddesk/` 与 `web/src/` 下的缺陷修复。`backend/tests/` 中的公开测试、`TASK.md`、`README.md`、`web/src/labels.ts` 中已有的中文文案可以作为回归依据。第三方依赖与许可证见 `SOURCES.md`、`THIRD_PARTY_NOTICES.md` 和 `third_party/`。
