# 独立审核记录

## 1. 审核范围

- 日期：2026-12-29
- 审核方：独立审核 agent（独立上下文，只读审核；未修改仓库）
- 审核材料：`TASK.md`、基线应用、公开测试、`verifier/`、`solution/`、`evidence/`、`SOURCES.md`、`THIRD_PARTY_NOTICES.md`
- 被审核分支（审核时）：`workspace` `922c364`、`solution-ref` `aa9b28a`、`alt-ref` `25aa4bb`、`evade-1` 至 `evade-6`

审核方使用本机 Python 3.10.11、Node.js 24.22.3、pnpm 11.28.5、Edge/Chromium，在独立临时目录中从干净归档/提交重新安装、构建、运行公开测试与 verifier，并单独复测了 SQL 预算、补丁应用与截图哈希。

## 2. 独立复现结果

审核方复现：

- `workspace`：公开后端 9/9、公开前端 6/6、构建成功，独立 verifier 10/31（21 条失败）。
- `solution-ref`：31/31；`alt-ref`：31/31。
- 8 个补丁对干净 `workspace` 的 `git apply --check` 全部通过。
- 6 个规避分支：`evade-1` 29/31（D1 的 `_` 与反斜杠）、`evade-2` 30/31（D7）、`evade-3` 30/31（D5）、`evade-4` 30/31（D6）、`evade-5` 30/31（D8）、`evade-6` 30/31（D9）。
- SQL 预算：baseline 8、reference 3、alt 4、evade-4 8。
- 8 张截图与 manifest 的 SHA-256 全部一致、8 个哈希互不相同、尺寸一致；抽看 01/02/05/07/08 与断言相符。

审核结论：AC1–AC5 均成立；**无阻塞性功能缺陷**，可以放行；发现 1 个中等覆盖缺口与若干低风险建议。

## 3. 审核发现与处置

### 3.1 中等：D5 状态机表未覆盖全部边

**发现**：审核方在临时副本中把 `scheduled` 的允许目标改成 `{in_progress, done}`（同时禁止合法的 `scheduled→cancelled`），原 31 条 verifier 仍全过。缺少的边：`open→in_progress`、`scheduled→open`、`scheduled→done`、`in_progress→scheduled`，以及合法的 `scheduled→cancelled`。

**处置**：已新增 `test_d5_transition_table_is_complete`，逐条验证：

- 允许：`open→scheduled`、`open→cancelled`、`scheduled→in_progress`、`scheduled→cancelled`、`in_progress→done`；
- 拒绝：`open→in_progress`、`open→done`、`scheduled→open`、`scheduled→done`、`in_progress→open`、`in_progress→scheduled`、`in_progress→cancelled`；
- 每个拒绝请求都再次 GET，确认状态与版本未变化。

verifier 从 31 条增加到 **32 条**；最终矩阵：`workspace` 10/32（22 失败）、`solution-ref` 32/32、`alt-ref` 32/32、`evade-3` 30/32（同时被 `test_d5_open_cannot_skip_to_done` 与 `test_d5_transition_table_is_complete` 拦截）。

### 3.2 低风险：D8 只断言搜索词保留

**发现**：原用例未断言 `status` 与 `due_before` 保留，只删除 `setSearch("")` 的实现仍可通过。

**处置**：`test_d8_pagination_preserves_filters` 现在同时设置搜索、状态 `open`、截止日期 `2027-06-01`，翻页后断言三者都保留。

### 3.3 低风险：D1 反斜杠基线前提表述不准确

**发现**：SQLite 默认 `LIKE` 无 `ESCAPE` 时反斜杠本身就是普通字符，原基线在反斜杠用例上能通过；“把反斜杠当通配符”的表述不准确。

**处置**：README 的 D1 描述改为“`%`/`_` 未转义；修复转义时反斜杠也须保持字面”；该用例保留为修复转义后的回归守卫，并在 `docs/VERIFIER-DESIGN.md` 说明。

### 3.4 低风险：D9 只验证 `version_conflict`

**发现**：其余错误码在页面上的中文映射未验证，只特判版本冲突的实现可能通过。

**处置**：`test_d9_version_conflict_keeps_drawer_open_and_shows_error` 新增第二个场景：把工单推进到 `in_progress`，在抽屉中改成 `done` 但不填处理结果；断言服务端 `resolution_required` 后，页面仍保留抽屉并显示“完成后必须填写处理结果”。

### 3.5 低风险：D1 未验证按工单编号搜索

**处置**：`test_d1_search_is_case_insensitive_across_customer_and_trims` 增加按新建工单 `reference` 搜索的断言。

### 3.6 低风险：D6 未测最坏页大小

**处置**：查询预算用例改为创建 50 条搜索专属工单、`page_size=50`，仍断言完整数据与 SQL ≤5。实测值仍为 `workspace=8`、`solution-ref=3`、`alt-ref=4`、`evade-4=8`。

### 3.7 低风险：文档表述、搜索提示与依赖清单编码

- 查询预算文档统一为 50 条、`page_size=50`；page_size 覆盖说明改为 2、8、50。
- 搜索框提示改为“搜索标题、工单编号或客户”，与契约一致（基线、参考解、替代解、规避分支同步）。
- `third_party/python_packages.json` 与 `node_packages.json` 统一为 UTF-8 无 BOM，并重新校验 29/184 条数量。
- `solution/`、`docs/`、`README.md`、`verifier/README.md` 的测试数与 commit 已同步为最终值。

### 3.8 未扩展项

- D7 仍覆盖搜索词竞态，不额外构造状态/截止日期切换的延迟竞态；已在 `docs/VERIFIER-DESIGN.md` 的已知范围中注明。
- 原生日期控件的格式提示由浏览器语言决定；应用自身文案为中文，已在 README 与设计文档注明。

## 4. 最终放行意见

独立审核原结论为“通过（无阻塞性缺陷），可以放行”，并要求完成主分支最终提交、补写审核记录、建议补全 D5 状态机边覆盖。

上述 D5 覆盖缺口与低风险项已处置；最终 32 条 verifier 在两类正确实现上 32/32，在基线与六个规避分支上按预期失败。待主分支最终提交并推送公开审查分支 `review-p18779`（冻结期间不推送 `main`）后，可交给工作台独立审查/发布。

## 5. 最终复核

审核方在最终分支上复核后回复：**“可放行。”**

复核确认：

- 最终 `workspace` 10/32、`solution-ref` 32/32、`alt-ref` 32/32、六个规避分支的失败用例与矩阵一致；
- 8 个补丁对最终 `workspace` 的 `git apply --check` 全部通过；
- 恢复错误流转表后，`test_d5_transition_table_is_complete` 会失败，旧规避已被拦截；
- D8、D9、D6、D1 的新增断言均在最终代码中；third_party JSON 为 UTF-8 无 BOM；截图哈希与 manifest 一致；SQL 预算 8/3/4/8 复测一致。

审核方提出的三条非阻塞小项也已处理：

1. `test_d5_transition_table_is_complete` 的拒绝用例统一携带 `assignee_id=1`，使 `invalid_transition` 的期望不依赖负责人校验顺序；
2. `SELF-CHECK.md` 已更正：8 张截图覆盖版本冲突，`resolution_required` 由浏览器用例验证、未单独截图；
3. `evidence/query-budget.json` 的测量时间已与 50 条口径同步。
