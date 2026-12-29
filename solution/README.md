# 参考解与规避验证补丁

所有补丁都是对 `workspace` 干净初始工作区的代码差异（仅 `backend/` 与 `web/`），不包含题面、README 与 verifier。

| 补丁 | 对应分支 | 角色 | 独立 verifier 结果 |
| --- | --- | --- | --- |
| `reference.patch` | `solution-ref` | 参考实现，D1–D9 全修复 | 32/32 |
| `alternate.patch` | `alt-ref` | 另一种正确实现 | 32/32 |
| `evade-1.patch` | `evade-1` | 只转义 `%`，`_` 与反斜杠仍为通配 | 30/32，拦截 D1 的 `_` 与反斜杠 |
| `evade-2.patch` | `evade-2` | 防抖代替请求取消/序号保护 | 31/32，拦截 D7 |
| `evade-3.patch` | `evade-3` | 允许 `open`/`scheduled` 向前跳过状态 | 30/32，拦截 D5 |
| `evade-4.patch` | `evade-4` | 保持负责人 N+1 查询 | 31/32，拦截 D6 |
| `evade-5.patch` | `evade-5` | 翻页时清空筛选 | 31/32，拦截 D8 |
| `evade-6.patch` | `evade-6` | PATCH 失败仍提示成功并关闭抽屉 | 31/32，拦截 D9 |

## 应用

```text
git switch -c my-fielddesk-fix workspace
git apply solution/reference.patch
```

所有补丁已在本机对 `workspace` 分支 `4615916e853a67632383eae3a7016a534c3e5a30` 执行 `git apply --check`，全部通过。

## 参考解与替代解的差异

- 参考解：`func.lower(...).contains(..., autoescape=True)`；CASE 聚合一次算出总数、未分派与各状态；`selectinload`；`UPDATE ... WHERE version = ?` 条件更新；`AbortController` 取消旧搜索；409 时使用响应里的 `current` 刷新表单。
- 替代解：手工转义 `%`、`_`、反斜杠后 `ILIKE`；按状态分组 + 未分派计数汇总；`joinedload`；同样用版本条件更新；请求序号丢弃旧响应；409 后重新 GET 当前工单。
