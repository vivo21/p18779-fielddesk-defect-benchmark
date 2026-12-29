# p18779 FieldDesk 题包 · 自查报告

状态：P3–P5 完成，冻结核查中；待工作台独立审查。公开审查分支 `review-p18779` 与本地 `main` 同提交，冻结期间不推送 `main`。

## 1. 内容与规格

- 题面、API 契约、9 个缺陷、状态机、错误码与 `data-testid` 见 `TASK.md`。
- 公开测试：后端 9 条、前端 6 条；每个分支实际执行并通过。
- 原创代码与虚构数据；原始创作与许可证见 `SOURCES.md`、`LICENSE`、`THIRD_PARTY_NOTICES.md`。
- 中文界面；状态编码在页面通过 `STATUS_LABELS` 映射；UI 文案回归测试 + 8 张人工查看的截图。
- 原生日期输入控件的格式提示由浏览器决定；应用可见文案、状态、错误与反馈为中文。

## 2. 交付物逐项对照

| 客户交付物 | 证据 | 状态 |
| --- | --- | --- |
| 任务说明 | `TASK.md` | 有 |
| 初始 workspace | `workspace` `4615916e853a67632383eae3a7016a534c3e5a30` | 有 |
| 参考解 | `solution-ref` `2fb939b83aca8d0baf9b2f2d80fe0abaedb94f77`；`solution/reference.patch` | 有 |
| 另一种正确实现 | `alt-ref` `43aa113336b8828260f853d8f8590f71e462da72`；`solution/alternate.patch` | 有 |
| verifier | `verifier/` 33 条测试 + 运行器 + 截图/预算/一致性脚本 | 有 |
| 规避验证 | `evade-1` 至 `evade-8` 分支与补丁 | 有 |
| 来源授权 | `SOURCES.md`、`LICENSE`、`THIRD_PARTY_NOTICES.md`、`third_party/` | 有 |

## 3. 证据覆盖

`evidence/screenshots/manifest.json`：8 张截图，全部由最终 `solution-ref` 生成；`commit=2fb939b8...`；8 个 SHA-256 互不相同；每张含视口/图像尺寸与 DOM 断言。

8 张截图覆盖：主视图、字面 `50%` 搜索、9 条全量汇总、翻页保留搜索/状态/截止日期、UTC 日期边界、详情抽屉、保存成功、版本冲突中文错误。`resolution_required` 中文错误由 D9 的浏览器用例验证，未单独截图。

人工逐张查看见：`evidence/screenshots/01` 至 `08`。

## 4. 测试有效性

完整分支矩阵见 `evidence/branch-matrix.json` 与 `evidence/runs/*.json`：

| 分支 | 公开后端 | 公开前端 | 构建 | verifier | 结论 |
| --- | --- | --- | --- | --- | --- |
| `workspace` | 9/9 | 6/6 | 成功 | 10/33 | 基线失败（23 条） |
| `solution-ref` | 9/9 | 6/6 | 成功 | 33/33 | 通过 |
| `alt-ref` | 9/9 | 6/6 | 成功 | 33/33 | 通过 |
| `evade-1` | 9/9 | 6/6 | 成功 | 31/33 | 仅 D1 的 `_` 与反斜杠失败 |
| `evade-2` | 9/9 | 6/6 | 成功 | 32/33 | 仅 D7 失败 |
| `evade-3` | 9/9 | 6/6 | 成功 | 31/33 | D5 跳级与完整流转表失败 |
| `evade-4` | 9/9 | 6/6 | 成功 | 32/33 | 仅 D6 失败 |
| `evade-5` | 9/9 | 6/6 | 成功 | 32/33 | 仅 D8 失败 |
| `evade-6` | 9/9 | 6/6 | 成功 | 32/33 | 仅 D9 失败 |
| `evade-7` | 9/9 | 6/6 | 成功 | 32/33 | 仅 D4 并发原子性失败 |
| `evade-8` | 9/9 | 6/6 | 成功 | 32/33 | 仅 D7 全时段旧响应失败 |

期望值是人工按契约写的字面值；没有实现生成的 golden 快照。所有失败请求后回读状态，确认未落库。

## 5. 真实输入验证

- 每个分支都从最终 commit 创建独立临时 worktree，重新安装前端依赖、构建、启动候选应用。
- 真实 Uvicorn smoke：`/api/health`、根页 HTML、前端静态资源、`/api/work-orders`。
- D4：真实 Uvicorn + 双线程 10 轮同版本 PATCH，逐轮断言恰一 200、一 409、最终 version 只增 1 且内容等于成功请求。
- 浏览器交互：真实 Edge/Chromium；D7 使用本地延迟代理，A 搜索延迟 1.8 秒；从输入 B 起连续 3.4 秒每约 20ms 采样，旧 A 结果不得写回。
- 查询预算：50 条搜索专属工单、6 名负责人、`page_size=50`；`workspace=8`、`solution-ref=3`、`alt-ref=4`、`evade-4=8`，预算 ≤5。

## 6. 仓库与可访问性

- 公开审查分支 `review-p18779`；分支清单见 `docs/BRANCHES.md`。
- 10 个补丁已对 `workspace` 的 `4615916e...` 执行 `git apply --check`，全部通过。
- `verifier/validate_evidence.py` 校验分支 SHA、11 分支矩阵、8 张截图哈希、third_party 数量与 UTF-8 编码、查询预算。
- 详见工作台交接的匿名访问与克隆复验记录。

## 7. 自述一致性

- 所有测试数、分支 SHA、依赖版本、查询语句数与最终实际输出一致。
- 参考解/替代解/规避分支 README 已按最终 verifier 33 条更新。
- `third_party/python_packages.json` 为 29 条、`node_packages.json` 为 184 条，均为 UTF-8 无 BOM。

## 8. 经济动作与范围

- 平台截止：2026-12-31T06:27:59.083619Z；`hand_in_window_hours=72`；`max_rework_rounds=3`；`delivery_channel=platform_only`；`escrow_status=funded`，金额 7695 分。
- 本轮只到“可交付、待独立审查”：不 POST `/solution`，不调用 `/messages`、`/bid`、认领/放弃/取消/知识包等会改变订单状态的接口。
- 验收通过后，必须提醒用户在 96 小时内到管理页分享订单（平台费 25%→10%）。知识包是否提交由用户放行后决定；本轮只准备素材，不提交。

## 已知范围

- D7 覆盖搜索词竞态；状态/截止日期切换的竞态未单独做延迟用例。
- D4 覆盖过期版本、冲突优先级、失败不落库、成功版本递增与真实 Uvicorn 双线程同版本并发；更大规模压测/吞吐不在验收范围。
- 查询预算为单请求、单进程 SQL 语句数，不是吞吐基准。
- 日期输入使用浏览器原生控件，其格式提示由浏览器语言决定。
- 原生日期输入提示与设备型号（如 `VX-2`）是浏览器控件/数据，不是业务枚举文案。
