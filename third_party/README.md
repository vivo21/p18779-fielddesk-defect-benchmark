# 第三方依赖清单

本目录保存 p18779 题包验证环境里实际安装的第三方包元数据快照。

| 文件 | 内容 | 生成方式 |
| --- | --- | --- |
| `python_packages.json` | 29 个 Python 发行包的名称、版本、许可证字段、分类信息与项目链接 | 读取 `.venv` 中 `importlib.metadata` |
| `node_packages.json` | 184 个 Node 包的名称、版本、许可证字段、仓库与主页 | 遍历 `web/node_modules/.pnpm` 的 `package.json` |

采集日期：2026-12-29。

本项目原创部分以 MIT License 发布，见仓库根目录 `LICENSE`；依赖来源、虚构数据声明与授权范围见 `SOURCES.md`；摘要见 `THIRD_PARTY_NOTICES.md`。
