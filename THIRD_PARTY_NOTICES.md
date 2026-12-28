# 第三方依赖许可证摘要

本项目的原创部分以 MIT License 发布；下列第三方组件归各自作者所有，按各自许可证使用。本文件是摘要，逐包名称、版本、许可证字段、项目链接与分类信息见：

- `third_party/python_packages.json`（29 个 Python 发行包）
- `third_party/node_packages.json`（184 个 Node 包）

两份清单由已安装环境的包元数据在 2026-12-29 生成。前端完整依赖图以 `web/pnpm-lock.yaml` 为准；后端直接依赖以 `backend/requirements.txt`、`backend/requirements-dev.txt` 与 `verifier/requirements.txt` 为准。

## Python

| 包 | 版本 | 许可证标识 | 项目来源 |
| --- | --- | --- | --- |
| FastAPI | 0.115.14 | MIT | https://github.com/fastapi/fastapi |
| Pydantic | 2.11.7 | MIT | https://github.com/pydantic/pydantic |
| SQLAlchemy | 2.0.41 | MIT | https://www.sqlalchemy.org |
| Uvicorn | 0.35.0 | BSD-3-Clause | https://www.uvicorn.org |
| pytest | 8.4.1 | MIT | https://docs.pytest.org |
| httpx | 0.28.1 | BSD-3-Clause | https://github.com/encode/httpx |
| Playwright for Python | 1.51.0 | Apache-2.0 | https://github.com/microsoft/playwright-python |

主要传递依赖包括 Starlette（BSD-3-Clause）、AnyIO（MIT）、h11（MIT）、Click（BSD-3-Clause）等，完整列表见 `third_party/python_packages.json`。

## Node

| 包 | 版本 | 许可证标识 | 项目来源 |
| --- | --- | --- | --- |
| React | 18.3.1 | MIT | https://github.com/facebook/react |
| React DOM | 18.3.1 | MIT | https://github.com/facebook/react |
| Vite | 5.4.14 | MIT | https://github.com/vitejs/vite |
| TypeScript | 5.7.2 | Apache-2.0 | https://github.com/microsoft/TypeScript |
| Vitest | 2.1.9 | MIT | https://github.com/vitest-dev/vitest |
| @vitejs/plugin-react | 4.3.4 | MIT | https://github.com/vitejs/vite-plugin-react |
| jsdom | 25.0.1 | MIT | https://github.com/jsdom/jsdom |
| @testing-library/react | 16.1.0 | MIT | https://github.com/testing-library/react-testing-library |
| @testing-library/jest-dom | 6.6.3 | MIT | https://github.com/testing-library/jest-dom |
| @testing-library/user-event | 14.5.2 | MIT | https://github.com/testing-library/user-event |

Node 依赖图的许可证分布为：MIT 164 个、ISC 8 个、Apache-2.0 6 个、BSD-2-Clause 2 个、BSD-3-Clause 2 个、CC-BY-4.0 1 个、MIT-0 1 个。完整列表与来源链接见 `third_party/node_packages.json`。

## 许可证文本

每个第三方包在安装目录中自带其许可证文件。Python 的元数据与许可证文件位于 `.venv/Lib/site-packages/<包>.dist-info/`，Node 的许可证文件位于 `web/node_modules/.pnpm/<包>/node_modules/<包>/`。发布或再分发时请同时保留相应的许可证文件。
