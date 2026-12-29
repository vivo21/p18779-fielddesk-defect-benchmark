【18779 FieldDesk 现场派单台 · B5 缺陷修复】reference solution / 2026-12-29

> **分支角色：参考实现。** 本分支在 `workspace` 干净基线上修复 `TASK.md` 的 D1–D9：`func.lower(...).contains(..., autoescape=True)` 字面搜索、UTC 次日零点边界、单条 CASE 全量汇总、`selectinload`、版本条件更新与状态机、`completed_at` 写入、`AbortController` 竞态保护、翻页保留筛选、抽屉保留 409 错误。公开后端 9/9、公开前端 6/6、构建成功、独立 verifier 32/32。

# FieldDesk 现场派单台

这是一个原创的全栈缺陷修复题初始工程，技术栈为 FastAPI + SQLAlchemy + SQLite 与 React + TypeScript + Vite。项目包含 24 条虚构演示工单、中文调度界面、公开冒烟测试，以及 9 个可复现缺陷。

完整任务说明、API 契约、缺陷清单与验收条件见 [TASK.md](TASK.md)。本仓库的完整交付包还包含独立 verifier、参考解分支、替代解分支与规避分支；本分支只提供做题所需的初始 workspace。

## 项目结构

| 路径 | 内容 |
| --- | --- |
| `backend/fielddesk/` | FastAPI 应用、SQLAlchemy 模型、领域服务、演示数据 |
| `backend/tests/` | 9 条公开后端测试 |
| `web/src/` | React 页面、接口封装、中文标签、样式与 6 条公开前端测试 |
| `web/` | Vite + TypeScript + pnpm 配置与锁文件 |
| `TASK.md` | 题目说明、契约、缺陷与完成条件 |
| `SOURCES.md` | 来源、虚构数据声明与授权说明 |
| `THIRD_PARTY_NOTICES.md` | 第三方依赖许可证摘要 |
| `third_party/` | Python 与 Node 依赖的机器可读来源/许可证清单 |

## 环境

- Python 3.10.11（已验证）
- Node.js 24.22.3（已验证；Node.js 20+ 可用）
- pnpm 11.28.5（锁文件格式 9.0）
- 无需外部数据库或网络服务

## 后端启动

在仓库根目录：

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
.venv\Scripts\python -m pytest backend\tests -q
.venv\Scripts\python -m uvicorn fielddesk.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

默认数据库：`data/fielddesk.db`。首次启动自动建表并写入演示数据。环境变量：

- `FIELDDESK_DB_PATH`：SQLite 文件路径
- `FIELDDESK_DATABASE_URL`：完整数据库 URL
- `FIELDDESK_SEED=0`：关闭演示数据
- `FIELDDESK_STATIC_DIR`：前端构建目录

## 前端启动与构建

```text
cd web
pnpm install --frozen-lockfile
pnpm test
pnpm build
```

开发模式：`pnpm dev`，访问 `http://127.0.0.1:5173/`。Vite 会把 `/api` 代理到 `http://127.0.0.1:8000`。

构建后由后端统一托管：访问 `http://127.0.0.1:8000/`。

## 公开测试基线

- 后端：9 条 pytest，全部通过。
- 前端：6 条 Vitest，全部通过。
- 构建：`tsc --noEmit` 与 `vite build` 成功。

公开测试只覆盖正常路径。9 个缺陷需要按照 `TASK.md` 自行补充测试并修复。

## 来源与授权

项目原创代码以 MIT 许可证发布，详见 [LICENSE](LICENSE)、[SOURCES.md](SOURCES.md) 与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。所有客户、站点、人员与工单均为虚构数据。
