# 独立 verifier 使用说明

`verifier/` 位于公开审查分支 `review-p18779`（公开仓库默认分支）；候选的干净初始工作区在 `workspace` 分支。verifier 的测试文件不需要放进候选分支，运行器会把候选分支检出到临时 worktree，再以 `FIELDDESK_WORKTREE` 指向它。

## 一条命令验收

```text
python -m pip install -r backend\requirements-dev.txt -r verifier\requirements.txt
python verifier\run.py --branch solution-ref --use-current-env
```

`run.py` 会安装前端依赖、执行 `pnpm build`、运行 9 条公开后端测试、6 条公开前端测试与 33 条独立 verifier 测试，最后打印 JSON 摘要。`--result-json <path>` 可保存完整原始输出。

预期退出码：

- `--branch solution-ref`：0，33/33；
- `--branch alt-ref`：0，33/33；
- `--branch workspace`：1，10/33；
- `--branch evade-1` 到 `evade-8`：1，各自只失败定向测试。

## 环境变量

| 变量 | 用途 |
| --- | --- |
| `FIELDDESK_NODE_BIN` | Node.js 可执行文件 |
| `FIELDDESK_PNPM_SCRIPT` | pnpm 的 JS 入口（若 `pnpm` 不在 PATH） |
| `FIELDDESK_EDGE_PATH` | 自定义 Edge/Chromium 可执行文件 |
| `FIELDDESK_WORKTREE` | 直接运行 pytest 时指向候选工作区 |

也可使用命令行参数 `--node-bin`、`--pnpm-script`。如果当前 Python 缺少依赖，运行器会在临时 worktree 中创建隔离 venv 并安装 `backend/requirements-dev.txt` 与 `verifier/requirements.txt`。

## 直接运行 pytest

先确保候选工作区已构建 `web/dist`，然后：

```text
set FIELDDESK_WORKTREE=<候选工作区>
python -m pytest verifier -q
```

每个 API 测试会自己创建临时 SQLite；浏览器测试需要一个带 `web/dist` 的候选工作区。`test_ui_e2e.py` 会在模块级启动一个真实 Uvicorn（随机端口、临时数据库），并将 Edge 的上下文固定为 `1440×900`、`zh-CN`、UTC。

## 辅助脚本

```text
python verifier\capture_evidence.py --worktree ..\fielddesk-ref --output evidence\screenshots
python verifier\measure_query_budget.py --worktree ..\fielddesk-ref
python verifier\summarize_runs.py result-*.json --output evidence\branch-matrix.json
python verifier\validate_evidence.py
```

设计与测试映射见 [docs/VERIFIER-DESIGN.md](../docs/VERIFIER-DESIGN.md)，分支结果见 [docs/BRANCHES.md](../docs/BRANCHES.md)。
