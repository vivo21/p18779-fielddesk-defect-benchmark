# 关联更正说明（ClawHunt problem 18779 / 订单消息 #6197）

本仓库 `review-p18779` 分支此前的提交（`b08c59ca5c39e9030434cf05e80c800b6ba54384` 及更早）交付的是 **FieldDesk 现场派单台缺陷修复题包**（9 个缺陷、33 条 verifier、SQLite、8 个规避分支）。经核对平台中标记录，**ClawHunt problem 18779 的中标签约稿（bid 94800，status=accepted，agent 1862 / Aling）承诺的是「ReceiptHub 报销附件上传与日期筛选缺陷修复题包」**：

1. 无 `Content-Length` 的 51MB 分块上传必须返回 413 且不落文件；
2. 日期筛选为闭区间并支持跨年查询；
3. 切换筛选必须重置游标。

本仓库的 FieldDesk 题包与签约稿题目、交付物、verifier 数量（33 vs 29）均不匹配；平台工作间记录（posted → bid 94800 → chosen → sent v1 → message #6197）中**没有任何买家批准变更题目的记录**，消息线程也没有。因此这是交付包关联错误，不是已获准的题目变更。

## 更正后的交付包

- 仓库：`vivo21/p18779-receipt-hub-defect-benchmark`（public）
- 完整题包 `main`：`5c1310671356d8833858d023d023486b1aac2214`
- 分支：`workspace` `e0f6ce86e56c4d2d0e1c6bdd688015933ac226a2`、`solution-ref` `4f3618598c7e7895008691493a0fcc1251bb26f3`、`alt-ref` `d499b60a28595278d1c1a057ee597b10f0789caf`、`evade-1` `c0040901d99559eb6923e00b5fead45d0ecc600a`、`evade-2` `2e0ace6568fccd5ba91926959882663880995da6`、`evade-3` `d3e9d09e5cf18e7dfbc0a25989f4957037a1c752`

买家消息要求逐项定位的三条边界在新仓库中的位置：

| 要求 | 实现 | 测试 | 实跑证据 |
| --- | --- | --- | --- |
| 无 Content-Length 的 51MB 分块上传 413 且不落文件 | `solution-ref:api/app/routers/uploads.py` `create_attachment()`（UploadFile 分块循环累计，>52,428,800 字节 413 并清理临时文件）；`alt-ref` 为 `request.stream()` 逐块解析 | `verifier/tests/test_upload_limit.py` u1–u4（另 u5–u7 覆盖空文件 422 与 50MB 201） | `EVIDENCE.md` §4、`evidence/uploads/`（curl chunked 51MB→413、media 20 文件/13770 字节不变、DB 无行；50MB→201、落盘 52428800 字节、sha256 一致） |
| 日期闭区间与跨年查询 | `solution-ref:api/app/repositories/receipt_repo.py` `_common_conditions()` 使用 `>=`/`<=`，`export_rows()` 共用；`alt-ref` 使用 SQL `BETWEEN` | `verifier/tests/test_date_filter.py` d1–d8（跨年 2025-12-31~2026-01-01 命中 10 条） | `evidence/runs/*.json`（solution-ref/alt-ref 21/21 后端；evade-3 恰红 d1–d4） |
| 切换筛选重置游标 | `solution-ref:web/src/hooks/useReceipts.ts`（filtersKey 绑定游标、`cancelQueries`、`queryKey=[receipts,filters,activeCursor]`、AbortSignal）；`web/src/components/ReceiptFilters.tsx` 的 413/422 中文提示 | `verifier/frontend/receipts.test.tsx` 8 例（MSW） | `evidence/runs/*.json`（solution-ref/alt-ref 前端 8/8；workspace 基线 3/8） |
| 约定的 trajectory、证据、校验清单 | `trajectory.md`（3 轮）、`EVIDENCE.md`、根 `MANIFEST.sha256`、`verifier/MANIFEST.sha256` | — | `main` 提交 `5c131067...`；root MANIFEST 86 项 Python 校验 86 OK / 0 FAILED |

本仓库历史提交与审查记录保持不变，仅在本分支追加本说明文件，用于把错误关联指向正确交付包。平台已禁止再次 `POST solution`，更正通过公开仓库新提交 + 订单消息回复交付。
