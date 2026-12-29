# p18779 独立审核记录（第 2 轮）

## 1. 本轮审核对象

- 审核轮次：第 2 轮（针对第 1 轮 fail 的两项放行漏洞与两项文档问题）
- 公开审查分支：`review-p18779`
- 受审代码/verifier 候选 commit：本文件所在提交（其完整 SHA 在独立复核完成后以仅文档提交回填）
- 审核方：独立审核 agent（只读审核；临时文件在审核方自己的目录）
- 本轮 verifier：**33 条**
- 分支：11 个（`workspace`、`solution-ref`、`alt-ref`、`evade-1`…`evade-8`）

### 代码与分支 commit

| 分支 | 完整 commit |
| --- | --- |
| `workspace` | `4615916e853a67632383eae3a7016a534c3e5a30` |
| `solution-ref` | `2fb939b83aca8d0baf9b2f2d80fe0abaedb94f77` |
| `alt-ref` | `43aa113336b8828260f853d8f8590f71e462da72` |
| `evade-1` | `c8cd7e79a5d0b96db1db721b44751cb5e69bca5e` |
| `evade-2` | `ffb7bb6413c03886d7a46e338d53c2ea3dc60801` |
| `evade-3` | `a386696c5aca95e6a94a0a845613cc542cbff07b` |
| `evade-4` | `7cba318ad2516fbc46c23abfebe14fa22d54674c` |
| `evade-5` | `0883bfbad359472854c0a1ad8c7f499823c1a8ab` |
| `evade-6` | `4ee51ec56f4c937ca5ce09c401c93d89ac7142c8` |
| `evade-7` | `cc7ef2f08fb4cc1845e7d1fa504f6b64d6fcfa7e` |
| `evade-8` | `577964619362bc41cfb2a9e630afb5defcc658e7` |

## 2. 第 1 轮缺陷的修复记录

### 2.1 D4 真实并发原子性

- 第 1 轮发现：只做顺序 version 校验、用 ORM 读-校验-setattr-commit 的非原子实现可通过 32/32 verifier，两个同版本并发 PATCH 都可能 200，静默丢失一个更新。
- 本轮新增 `test_d4_concurrent_same_version_is_atomic`：真实 Uvicorn 上 10 轮并发，每轮两个线程同时以 `version=1` PATCH 不同标题；断言恰一个 200、一个 409 `version_conflict`、409 的 `current` 为成功后的 version=2、最终 version 只增 1 且 title 等于成功请求，并在失败时保留完整响应。
- 新增规避分支 `evade-7`：保留顺序 version 校验，把条件 UPDATE 改成 ORM 读-校验-setattr-commit；其余按参考解。该分支独立结果为 `32/33`，唯一失败是 `test_d4_concurrent_same_version_is_atomic`。
- 两套正确实现 `solution-ref` / `alt-ref` 均为 `33/33`。

### 2.2 D7 全时段旧响应拦截

- 第 1 轮发现：仅看最终状态，2200ms 纯防抖可在输入 B 后 1.8 秒时让旧 A 的两条结果写回界面，但最终又回到 B，verifier 仍 32/32。
- 本轮把 `test_d7_latest_search_response_wins` 改为：从输入 B 起连续 3.4 秒每约 20ms 采样；若输入框已是 B 而行数变成 A 独有结果的 2 条，任一采样即失败；同时保留最终只显示 B 的 1 条断言。
- 新增规避分支 `evade-8`：在 `evade-2` 基础上把 180ms 防抖改成 2200ms，不加取消/序号保护；独立结果为 `32/33`，唯一失败是 `test_d7_latest_search_response_wins`。
- 两套正确实现均通过该测试；`evade-2`（180ms）也被同一测试拦截。

### 2.3 文档与证据同步

- 公开仓库实际默认分支为 `review-p18779`、无 `main`；入口 README 与 `verifier/README.md` 已改为描述实际公开审查分支及 `main` 的冻结发布时点。
- D6 口径统一为 50 条搜索专属工单、`page_size=50`；`docs/VERIFIER-DESIGN.md`、`docs/BRANCHES.md` 已同步。
- GitHub tree API 的 109 条记录实为 95 个 blob 文件 + 14 个目录；工作台 `selfcheck.md` 已按实际口径改写。
- 新增 `evade-7`、`evade-8` 补丁并重新生成 10 个补丁，均对 `workspace` 的 `4615916e...` 执行 `git apply --check` 通过。

## 3. 最终分支矩阵（本轮 33 条 verifier）

| 分支 | 公开后端 | 公开前端 | 构建 | verifier | 预期/实际 |
| --- | --- | --- | --- | --- | --- |
| `workspace` | 9/9 | 6/6 | 成功 | 10/33 | 基线失败 23 条 |
| `solution-ref` | 9/9 | 6/6 | 成功 | 33/33 | 通过 |
| `alt-ref` | 9/9 | 6/6 | 成功 | 33/33 | 通过 |
| `evade-1` | 9/9 | 6/6 | 成功 | 31/33 | D1 的 `_` 与反斜杠 |
| `evade-2` | 9/9 | 6/6 | 成功 | 32/33 | D7 |
| `evade-3` | 9/9 | 6/6 | 成功 | 31/33 | D5 跳级与全流转表 |
| `evade-4` | 9/9 | 6/6 | 成功 | 32/33 | D6 |
| `evade-5` | 9/9 | 6/6 | 成功 | 32/33 | D8 |
| `evade-6` | 9/9 | 6/6 | 成功 | 32/33 | D9 |
| `evade-7` | 9/9 | 6/6 | 成功 | 32/33 | D4 并发原子性 |
| `evade-8` | 9/9 | 6/6 | 成功 | 32/33 | D7 全时段旧 DOM |

原始 JSON：`evidence/runs/*.json`；汇总：`evidence/branch-matrix.json`。

## 4. 独立复核

本轮独立复核由独立审核 agent 在候选 commit 上执行。复核命令、结论与最终 commit 回填见本节后续更新。
