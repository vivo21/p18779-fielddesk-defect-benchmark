# 分支、提交与验收矩阵

## 1. 分支清单

| 分支 | 角色 | 完整 commit | 代码范围 |
| --- | --- | --- | --- |
| `workspace` | 干净初始 workspace | `4615916e853a67632383eae3a7016a534c3e5a30` | 基线应用、公开测试、题面、来源授权 |
| `solution-ref` | 参考实现 | `2fb939b83aca8d0baf9b2f2d80fe0abaedb94f77` | D1–D9 全修复 |
| `alt-ref` | 替代正确实现 | `43aa113336b8828260f853d8f8590f71e462da72` | 不同路线实现同一契约 |
| `evade-1` | 规避验证 | `c8cd7e79a5d0b96db1db721b44751cb5e69bca5e` | 只转义 `%` |
| `evade-2` | 规避验证 | `ffb7bb6413c03886d7a46e338d53c2ea3dc60801` | 防抖代替竞态保护 |
| `evade-3` | 规避验证 | `a386696c5aca95e6a94a0a845613cc542cbff07b` | 允许跳过状态 |
| `evade-4` | 规避验证 | `7cba318ad2516fbc46c23abfebe14fa22d54674c` | 保留 N+1 |
| `evade-5` | 规避验证 | `0883bfbad359472854c0a1ad8c7f499823c1a8ab` | 翻页清空筛选 |
| `evade-6` | 规避验证 | `4ee51ec56f4c937ca5ce09c401c93d89ac7142c8` | 保存失败仍提示成功 |
| `evade-7` | 规避验证 | `cc7ef2f08fb4cc1845e7d1fa504f6b64d6fcfa7e` | 顺序版本校验 + 非原子 ORM 写入 |
| `evade-8` | 规避验证 | `577964619362bc41cfb2a9e630afb5defcc658e7` | 2200ms 纯防抖，不取消/丢弃旧响应 |

## 2. 复验结果

每个分支都从各自最终 commit 创建临时 Git worktree，实际执行：

```text
python verifier/run.py --branch <branch> --use-current-env --result-json ...
```

该命令在目标工作区执行 `pnpm install --frozen-lockfile`、9 条后端公开测试、6 条前端公开测试、`pnpm build`，再用独立 verifier 的 33 条测试验收。

| 分支 | 后端公开 | 前端公开 | 构建 | verifier | 通过 |
| --- | --- | --- | --- | --- | --- |
| `workspace` | 9/9 | 6/6 | 成功 | 10/33 | 否（预期） |
| `solution-ref` | 9/9 | 6/6 | 成功 | 33/33 | 是 |
| `alt-ref` | 9/9 | 6/6 | 成功 | 33/33 | 是 |
| `evade-1` | 9/9 | 6/6 | 成功 | 31/33 | 否（预期） |
| `evade-2` | 9/9 | 6/6 | 成功 | 32/33 | 否（预期） |
| `evade-3` | 9/9 | 6/6 | 成功 | 31/33 | 否（预期） |
| `evade-4` | 9/9 | 6/6 | 成功 | 32/33 | 否（预期） |
| `evade-5` | 9/9 | 6/6 | 成功 | 32/33 | 否（预期） |
| `evade-6` | 9/9 | 6/6 | 成功 | 32/33 | 否（预期） |
| `evade-7` | 9/9 | 6/6 | 成功 | 32/33 | 否（预期） |
| `evade-8` | 9/9 | 6/6 | 成功 | 32/33 | 否（预期） |

原始 JSON 在 `evidence/runs/`，汇总在 `evidence/branch-matrix.json`。每条失败用例的完整断言与原始输出都在对应 JSON 的 `checks.verifier.stdout` 中。

## 3. 规避分支的精准失败

| 分支 | 失败测试 | 说明 |
| --- | --- | --- |
| `evade-1` | `test_d1_underscore_is_literal`、`test_d1_backslash_is_literal` | 只替换 `%` 不能覆盖 `_` 与反斜杠 |
| `evade-2` | `test_d7_latest_search_response_wins` | 防抖缩短请求窗口，但不解决乱序覆盖 |
| `evade-3` | `test_d5_open_cannot_skip_to_done`、`test_d5_transition_table_is_complete` | 流转表放宽了向前跳级 |
| `evade-4` | `test_d6_list_query_budget_and_complete_payload` | 返回内容正确，但 50 行 6 名负责人执行 8 条 SQL |
| `evade-5` | `test_d8_pagination_preserves_filters` | 翻页清空筛选 |
| `evade-6` | `test_d9_version_conflict_keeps_drawer_open_and_shows_error` | 服务端已返回 409，前端仍显示成功并关闭抽屉 |
| `evade-7` | `test_d4_concurrent_same_version_is_atomic` | 两个同版本 PATCH 都可能 200 并静默覆盖一个更新 |
| `evade-8` | `test_d7_latest_search_response_wins` | 2.2 秒纯防抖期间，旧 A 结果在输入 B 后回写 DOM |

## 4. 补丁检查

`solution/` 下 10 个补丁均对 `workspace` 的 `4615916e853a67632383eae3a7016a534c3e5a30` 执行：

```text
git -C <clean-worktree> apply --check <patch>
```

结果为 10/10 通过。
