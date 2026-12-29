# 客户验收标准 → 交付证据

客户验收标准（来自任务全文）：

1. 一道完整的「FastAPI + React·缺陷修复」题：任务说明、初始 workspace、参考解、verifier 齐全。
2. 环境能独立启动并稳定复现。
3. verifier 由工程师独立设计复核，覆盖功能与回归，含正确性检查，适用时含性能/交互。
4. 不完整实现与规避测试不通过；不同正确实现均通过。
5. 附来源与授权说明。

## AC1 · 完整题包

| 交付物 | 证据 | 状态 |
| --- | --- | --- |
| 任务说明 | [TASK.md](../TASK.md)：背景、技术栈、API 契约、9 个缺陷、状态机、验收钩子、完成条件 | 有 |
| 初始 workspace | `workspace` 分支 `4615916e853a67632383eae3a7016a534c3e5a30`：FastAPI + React 可运行基线、24 条虚构工单、9 条公开后端测试、6 条公开前端测试 | 有 |
| 参考解 | `solution-ref` 分支 `2fb939b83aca8d0baf9b2f2d80fe0abaedb94f77`；[solution/reference.patch](../solution/reference.patch)；[docs/BRANCHES.md](BRANCHES.md) | 有 |
| 替代正确解 | `alt-ref` 分支 `43aa113336b8828260f853d8f8590f71e462da72`；[solution/alternate.patch](../solution/alternate.patch) | 有 |
| verifier | [verifier/](../verifier/)：33 条测试、运行器、截图脚本、查询预算测量、结果汇总；设计说明 [docs/VERIFIER-DESIGN.md](VERIFIER-DESIGN.md) | 有 |
| 规避验证 | `evade-1` 至 `evade-8` 八个分支及补丁；每个只失败定向测试 | 有 |

## AC2 · 独立启动与稳定复现

实际执行：

- `workspace` 分支：后端公开测试 9/9、前端公开测试 6/6、`pnpm build` exit 0。
- 每个测试分支都从最终 commit 创建全新临时 worktree，重新 `pnpm install --frozen-lockfile` 并构建，再执行独立 verifier。
- `test_ac2_real_uvicorn_serves_api_and_built_ui` 真实启动 Uvicorn，验证 `/api/health`、构建后的 `index.html`、前端静态资源与 `/api/work-orders`。
- `evidence/environment.json` 记录 Python 3.10.11、Node.js 24.22.3、pnpm 11.28.5、Git 2.56.0、Edge/Chromium 与全部关键依赖版本。
- `evidence/runs/*.json` 保存每个分支的原始命令、退出码、完整 stdout/stderr、commit 与耗时。

证据：[evidence/branch-matrix.json](../evidence/branch-matrix.json)、[evidence/runs/](../evidence/runs/)、[evidence/environment.json](../evidence/environment.json)。

## AC3 · 独立 verifier 与覆盖

### 功能与正确性

- D1：4 条 API 测试（`%`、`_`、反斜杠、大小写/客户字段/去空白）。
- D2：4 条 API + 1 条浏览器测试（全量汇总、空态、状态筛选、稳定分页、页面卡片）。
- D3：2 条 UTC 日期边界测试。
- D4：5 条版本冲突/优先级/版本递增/缺参测试 + 真实 Uvicorn 双线程同版本并发原子性测试。
- D5：11 条状态机、完整流转表、终态、负责人、处理结果、`completed_at` 测试。
- D6：1 条真实 SQL 计数测试 + 独立四分支测量。
- D7–D9：3 条 Playwright 浏览器交互测试。
- 真实启动与中文文案回归各 1 条。

完整测试表见 [docs/VERIFIER-DESIGN.md](VERIFIER-DESIGN.md)。

### 回归

正常搜索、大小写与空白、稳定排序、分页不重不漏、空结果、状态筛选组合、合法流转、版本递增、缺参 422、未知负责人 422、保存成功提示、中文枚举映射、真实 Uvicorn 托管。

### 性能与交互

- **性能**：`test_d6_list_query_budget_and_complete_payload` 在 SQLAlchemy 引擎上统计真实 SQL，50 条数据覆盖 6 名负责人，预算 ≤5。实测 `workspace=8`、`solution-ref=3`、`alt-ref=4`、`evade-4=8`。
- **交互**：Playwright + Edge 在真实页面验证 D2、D7、D8、D9；D7 使用网络层延迟代理，不使用页面内伪造延迟；在输入最新搜索 B 后的整个 3.4 秒窗口内每约 20 毫秒采样 DOM，旧请求 A 的两条结果一旦在搜索框为 B 时出现即失败。

### 独立设计复核

- 期望值按 `TASK.md` 人工写成字面值，未用实现生成 golden。
- 每个失败路径之后回读数据库状态，确认没有写入。
- 两类正确实现与八个定向规避分支实际运行，结果见 [docs/BRANCHES.md](BRANCHES.md)。
- 独立审核记录见 [docs/REVIEW.md](REVIEW.md)。

## AC4 · 规避失败、不同正确实现通过

实际结果：

| 类别 | 分支 | 结果 |
| --- | --- | --- |
| 基线 | `workspace` | 合并公开测试全过但 verifier 仅 10/33（23 失败） |
| 正确实现 A | `solution-ref` | 33/33 |
| 正确实现 B | `alt-ref` | 33/33（不同检索转义、汇总查询、关联加载、竞态保护与冲突刷新路线） |
| 规避 1 | `evade-1` | 31/33，仅 D1 的 `_`/反斜杠失败 |
| 规避 2 | `evade-2` | 32/33，仅 D7 失败 |
| 规避 3 | `evade-3` | 31/33，仅 D5 跳级与完整状态机表失败 |
| 规避 4 | `evade-4` | 32/33，仅 D6 失败 |
| 规避 5 | `evade-5` | 32/33，仅 D8 失败 |
| 规避 6 | `evade-6` | 32/33，仅 D9 失败 |
| 规避 7 | `evade-7` | 32/33，仅 D4 并发原子性失败 |
| 规避 8 | `evade-8` | 32/33，仅 D7 全时段旧响应失败 |

原始输出：[evidence/runs/](../evidence/runs/)；矩阵：[evidence/branch-matrix.json](../evidence/branch-matrix.json)。

## AC5 · 来源与授权

- [LICENSE](../LICENSE)：原创代码、文档、虚构数据以 MIT License 发布。
- [SOURCES.md](../SOURCES.md)：原创声明、代码来源、虚构数据声明、AI 训练/评测授权范围、无真实个人隐私/有效凭证/第三方无权内容。
- [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)：Python 与 Node 直接依赖的许可证摘要。
- `third_party/python_packages.json`：29 个 Python 发行包的实际元数据。
- `third_party/node_packages.json`：184 个 Node 包的实际元数据。
- 界面无外部图片、音频、视频、地图或需联网素材；所有视觉素材由本项目 CSS 原创。
