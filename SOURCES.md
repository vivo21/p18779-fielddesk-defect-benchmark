# 来源与授权说明

## 原始创作声明

本项目的业务故事、数据结构、API 契约、中文界面、错误码、演示数据、公开测试与缺陷设计均为 p18779 题包专门创作。代码没有复制任何真实客户的生产项目，也没有包含真实生产数据、有效凭证、个人隐私或无权对外交付的第三方内容。

客户名称、站点名称、人员姓名、工单编号、描述与处理结果全部为虚构。工单日期、状态、负责人等数据以确定性的方式写在 `backend/fielddesk/seed.py` 中，仅用于演示与评测。

界面没有使用外部图片、图标字体、音频、视频、地图或需要联网加载的设计素材。页面的颜色、布局与组件样式写在 `web/src/styles.css` 中，属于本项目原创。

## 代码来源

| 部分 | 来源 | 说明 |
| --- | --- | --- |
| `backend/fielddesk/` | 本项目原创 | FastAPI 应用、SQLAlchemy 模型、服务层、SQLite 演示数据 |
| `backend/tests/` | 本项目原创 | 公开冒烟测试，覆盖正常创建、排序、筛选、合法流转与校验 |
| `web/src/` | 本项目原创 | React 页面、组件、接口封装、中文标签、样式与公开测试 |
| `verifier/` | 本项目原创 | 独立验收测试、分支运行器、页面交互验证 |
| 框架与依赖 | 开源社区 | 版本、来源与许可证见 `THIRD_PARTY_NOTICES.md`、`third_party/` |

项目没有从数据集、开源业务模板或第三方题包复制题目。缺陷是按真实全栈工程中常见的查询转义、版本控制、状态机、查询预算、异步竞态、分页状态与错误处理问题独立设计的。

## 授权

本项目原创代码与文档以 MIT License 发布，版权人为 `p18779 FieldDesk benchmark authors`，全文见 [LICENSE](LICENSE)。

在遵守第三方依赖各自许可证的前提下，上述原创内容可用于：

- 软件工程、全栈开发与缺陷修复能力的评测；
- AI 模型训练、评测、改写与再加工；
- 复制、修改、分发与再许可；
- 作为其他缺陷修复题包的结构参考。

第三方依赖仍归各自作者所有，按各自的 MIT、BSD、Apache-2.0、ISC、CC-BY-4.0 等许可证使用。许可证摘要见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)；逐包版本、许可证标识与来源链接见 `third_party/python_packages.json` 与 `third_party/node_packages.json`。

## 依赖环境与可复现性

已验证环境：

- Python 3.10.11
- FastAPI 0.115.14、Pydantic 2.11.7、SQLAlchemy 2.0.41、Uvicorn 0.35.0
- pytest 8.4.1、httpx 0.28.1、Playwright 1.51.0
- Node.js 24.22.3、pnpm 11.28.5
- React 18.3.1、Vite 5.4.14、TypeScript 5.7.2、Vitest 2.1.9
- Microsoft Edge（Chromium）用于页面交互验收

后端依赖固定在 `backend/requirements.txt` 与 `backend/requirements-dev.txt`；前端依赖固定在 `web/package.json` 与 `web/pnpm-lock.yaml`。

## 许可与使用边界

本项目没有购买素材，也没有使用需要署名以外的商业素材。第三方包的完整许可证文本随包分发，并可从其官方仓库或软件包元数据中读取。引用本项目时请保留 [LICENSE](LICENSE) 与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
