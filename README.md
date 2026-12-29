# p18779 · FieldDesk 现场派单台缺陷修复题包

> 公开仓库默认分支 `review-p18779` 是完整审查包：基线应用 + 题面 + 独立 verifier + 参考补丁 + 证据。  
> 做题用的干净初始工作区是 `workspace` 分支；参考解、替代解和 8 个规避分支分别独立存在。
>
> 本地 `main` 与 `review-p18779` 保持同一提交；冻结期间不推送 `main`，待独立审查放行后由工作台发布。

本单要求交付一个完整的「FastAPI + React·缺陷修复」题：任务说明、初始 workspace、参考解、verifier、来源与授权齐全，并且环境可独立启动、不同正确实现通过、不完整/规避实现被拦截。

## 一、任务摘要

**FieldDesk** 是一个运维调度工作台：调度员查看维修工单、按搜索词/状态/UTC 截止日期筛选、翻页、在详情抽屉中修改负责人、状态与处理结果。

初始工程可以启动，公开测试也通过；但用户报告了 9 个缺陷：

| 编号 | 缺陷 | 层级 |
| --- | --- | --- |
| D1 | `search` 的 `%`/`_` 未转义，字面搜索错误（修复转义时反斜杠也须保持字面） | FastAPI / SQLAlchemy |
| D2 | 汇总卡片只统计当前页，不统计完整筛选集 | FastAPI |
| D3 | `due_before` 漏掉指定 UTC 当日的工单 | FastAPI |
| D4 | PATCH 忽略 `version`，过期版本静默覆盖 | FastAPI / 并发语义 |
| D5 | 非法状态流转、终态修改、完成缺少负责人/处理结果被放行 | 领域服务 |
| D6 | 列表接口存在负责人 N+1 查询，超出查询预算 | SQLAlchemy |
| D7 | 搜索旧响应覆盖新结果 | React 异步交互 |
| D8 | 翻页时搜索、状态、截止日期被清空 | React 状态 |
| D9 | 保存失败时抽屉关闭并提示“工单已更新” | React 错误处理 |

完整题面、API 契约、状态机、错误码、`data-testid` 与完成条件在 [TASK.md](TASK.md)。

## 二、交付内容

| 内容 | 位置 |
| --- | --- |
| 任务说明 | [TASK.md](TASK.md) |
| 基线应用 | `review-p18779` 根目录的 `backend/` 与 `web/`（与 `workspace` 分支同一套业务代码） |
| 干净初始 workspace | `workspace` 分支（无 verifier、无参考解、无规避分支） |
| 参考实现 | `solution-ref` 分支；补丁 [solution/reference.patch](solution/reference.patch) |
| 另一种正确实现 | `alt-ref` 分支；补丁 [solution/alternate.patch](solution/alternate.patch) |
| 8 个规避/不完整实现 | `evade-1` 至 `evade-8` 分支；补丁在 `solution/evade-*.patch` |
| 独立 verifier | [verifier/](verifier/)（33 条测试 + 运行器 + 截图脚本 + 查询预算测量） |
| 原始验收记录 | [evidence/runs/](evidence/runs/) 与 [evidence/branch-matrix.json](evidence/branch-matrix.json) |
| 页面截图与 DOM 断言 | [evidence/screenshots/](evidence/screenshots/)（8 张，SHA-256 互不相同） |
| 查询预算实测 | [evidence/query-budget.json](evidence/query-budget.json) |
| 版本环境 | [evidence/environment.json](evidence/environment.json) |
| 来源与授权 | [LICENSE](LICENSE)、[SOURCES.md](SOURCES.md)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)、`third_party/` |
| verifier 设计与 AC 映射 | [docs/VERIFIER-DESIGN.md](docs/VERIFIER-DESIGN.md)、[docs/AC-MAPPING.md](docs/AC-MAPPING.md) |
| 分支与结果表 | [docs/BRANCHES.md](docs/BRANCHES.md) |
| 独立审核记录 | [docs/REVIEW.md](docs/REVIEW.md) |
| 仓库内自查报告 | [SELF-CHECK.md](SELF-CHECK.md) |

## 三、分支与提交

| 分支 | 角色 | 完整 commit |
| --- | --- | --- |
| `workspace` | 干净初始 workspace | `4615916e853a67632383eae3a7016a534c3e5a30` |
| `solution-ref` | 参考实现，D1–D9 全修复 | `2fb939b83aca8d0baf9b2f2d80fe0abaedb94f77` |
| `alt-ref` | 另一种正确实现 | `43aa113336b8828260f853d8f8590f71e462da72` |
| `evade-1` | 只转义 `%`，保留 `_` 与反斜杠通配 | `c8cd7e79a5d0b96db1db721b44751cb5e69bca5e` |
| `evade-2` | 用防抖代替请求取消/序号保护 | `ffb7bb6413c03886d7a46e338d53c2ea3dc60801` |
| `evade-3` | 允许向前跳过状态 | `a386696c5aca95e6a94a0a845613cc542cbff07b` |
| `evade-4` | 保留负责人 N+1 | `7cba318ad2516fbc46c23abfebe14fa22d54674c` |
| `evade-5` | 翻页时清空筛选 | `0883bfbad359472854c0a1ad8c7f499823c1a8ab` |
| `evade-6` | PATCH 失败仍提示成功并关闭抽屉 | `4ee51ec56f4c937ca5ce09c401c93d89ac7142c8` |
| `evade-7` | 保留顺序 version 校验但使用非原子 ORM 写入 | `cc7ef2f08fb4cc1845e7d1fa504f6b64d6fcfa7e` |
| `evade-8` | 2200ms 纯防抖，不取消或丢弃旧响应 | `577964619362bc41cfb2a9e630afb5defcc658e7` |

参考解/替代解都基于 `workspace`，只修改后端 `backend/fielddesk/` 与前端 `web/src/` 中的缺陷逻辑；分支 README 记录各自的改动路线与预期验收结果。

## 四、验证结果

环境：Windows 10（10.0.26300）、Python 3.10.11、Node.js 24.22.3、pnpm 11.28.5、Microsoft Edge（Chromium）。Python/Node 依赖的关键版本见 [evidence/environment.json](evidence/environment.json)，全量清单见 `third_party/`。

每个分支都实际执行了：`pnpm install --frozen-lockfile` → 后端公开测试 → 前端公开测试 → 前端构建 → 独立 verifier。

| 分支 | 公开后端 | 公开前端 | 构建 | 独立 verifier | 结论 |
| --- | --- | --- | --- | --- | --- |
| `workspace` | 9/9 | 6/6 | 成功 | 10 通过 / 23 失败 | 基线应失败 |
| `solution-ref` | 9/9 | 6/6 | 成功 | **33/33** | 通过 |
| `alt-ref` | 9/9 | 6/6 | 成功 | **33/33** | 通过 |
| `evade-1` | 9/9 | 6/6 | 成功 | 31/33 | 仅拦截 D1 的 `_` 与反斜杠用例 |
| `evade-2` | 9/9 | 6/6 | 成功 | 32/33 | 仅拦截 D7 竞态用例 |
| `evade-3` | 9/9 | 6/6 | 成功 | 31/33 | 拦截 D5 跳级与完整状态机表用例 |
| `evade-4` | 9/9 | 6/6 | 成功 | 32/33 | 仅拦截 D6 查询预算用例 |
| `evade-5` | 9/9 | 6/6 | 成功 | 32/33 | 仅拦截 D8 翻页保留筛选用例 |
| `evade-6` | 9/9 | 6/6 | 成功 | 32/33 | 仅拦截 D9 保存错误用例 |
| `evade-7` | 9/9 | 6/6 | 成功 | 32/33 | 仅拦截 D4 并发原子性用例 |
| `evade-8` | 9/9 | 6/6 | 成功 | 32/33 | 仅拦截 D7 全时段旧响应用例 |

33 条 verifier 测试 = 31 条缺陷验收 + 1 条真实 Uvicorn 启动/前端托管 smoke + 1 条中文文案回归。D1–D9 的逐条测试映射见 [docs/VERIFIER-DESIGN.md](docs/VERIFIER-DESIGN.md)。

### 查询预算

同一请求创建条件：搜索专属 50 条工单、覆盖 6 名负责人。真实执行的 SQL 语句数（含汇总、分页数据、负责人加载）：

| 分支 | SQL 语句数 | ≤5 预算 |
| --- | --- | --- |
| `workspace` | 8 | 否 |
| `solution-ref` | 3 | 是 |
| `alt-ref` | 4 | 是 |
| `evade-4` | 8 | 否 |

由 `verifier/measure_query_budget.py` 以 SQLAlchemy `before_cursor_execute` 事件实测，详见 [evidence/query-budget.json](evidence/query-budget.json)。

### 页面截图

8 张真实 Edge/Chromium 截图，全部带 DOM 断言、视口/图像尺寸与 SHA-256，清单见 [evidence/screenshots/manifest.json](evidence/screenshots/manifest.json)。覆盖主视图、字面搜索、全量汇总、翻页保留筛选、UTC 日期边界、详情抽屉、保存成功与版本冲突错误。

## 五、如何复现

### 1. 环境准备

- Python 3.10+
- Node.js 20+ 与 pnpm 9+（锁文件为 9.0）
- Microsoft Edge 或 Chromium（页面验收使用）

如 Node/pnpm 不在 `PATH`，可通过环境变量或运行参数指定：

```text
FIELDDESK_NODE_BIN=<node 可执行文件>
FIELDDESK_PNPM_SCRIPT=<pnpm.mjs 路径>
```

或：

```text
python verifier/run.py --node-bin <node可执行文件> --pnpm-script <pnpm.mjs路径> --branch solution-ref
```

### 2. 一条命令验收任意分支

在仓库根目录：

```text
python -m pip install -r backend\requirements-dev.txt -r verifier\requirements.txt
python verifier\run.py --branch solution-ref --use-current-env --result-json evidence\runs\recheck-solution-ref.json
```

`verifier/run.py` 会：

1. 从本仓库创建目标分支的临时 worktree；
2. 安装前端依赖并构建当前候选前端；
3. 运行公开后端/前端测试；
4. 用独立 verifier 启动候选应用并执行 API、SQL 预算与浏览器交互测试；
5. 输出 JSON，并清理临时 worktree（`--keep` 可保留）。

`--branch workspace` 应返回非零（基线 23 条失败）；`--branch solution-ref` 与 `--branch alt-ref` 应返回 0；8 个 `evade-*` 应各自只失败对应测试。

### 3. 从干净工作区应用补丁

```text
git switch -c my-fielddesk-fix workspace
git apply solution/reference.patch
```

`solution/` 中的 10 个补丁均已对 `workspace` 分支执行 `git apply --check`，全部通过。

### 4. 重出截图

```text
git worktree add ..\fielddesk-ref solution-ref
python verifier\capture_evidence.py --worktree ..\fielddesk-ref --output evidence\screenshots
```

脚本会断言页面状态、写入 `manifest.json`，并检查 8 张截图 SHA-256 互不相同。

### 5. 重测查询预算

```text
python verifier\measure_query_budget.py --worktree ..\fielddesk-ref
```

### 6. 核对证据一致性

```text
python verifier\validate_evidence.py
```

该脚本核对：分支 SHA 与 README 一致、11 分支矩阵计数、8 张截图的哈希/尺寸、第三方清单数量与 UTF-8 编码、SQL 预算实测值。

## 六、来源与许可

- 原创代码、业务故事、虚构数据、界面、题面、verifier 以 MIT License 发布：见 [LICENSE](LICENSE)。
- 所有客户、站点、人员、工单与处理结果均为虚构，无真实生产数据、个人隐私或有效凭证：见 [SOURCES.md](SOURCES.md)。
- 第三方依赖按各自许可证使用；逐包版本与许可证清单：[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)、`third_party/python_packages.json`（29 个）、`third_party/node_packages.json`（184 个）。

## 七、已知范围

- 页面使用固定每页 8 条；分页与筛选的接口测试通过 `page_size` 覆盖更多边界。
- 界面文案为中文；商品/设备型号（如 `VX-2`、`50A`）作为数据保留。
- 日期输入使用浏览器原生日期控件，其格式提示由浏览器语言决定。
- `review-p18779` 根目录的基线应用与 `workspace` 分支业务代码一致；评审请以 `workspace` 作为候选起点，以 `review-p18779` 作为题面/verifier/证据包。
