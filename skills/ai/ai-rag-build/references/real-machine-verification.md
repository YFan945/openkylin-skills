# 真机验证记录（ai-rag-build）

> 本文件记录 `ai-rag-build` 在真实 openKylin 机器上的验证结果。与
> `linux-generic/astron-rpa-linux-runbook/references/real-machine-verification.md`
> 分开存放：本文件只覆盖 RAG 技能自身，不含 linux 套件内容。

## 验证对象与日期

- 机器：openKylin **3.0 (huanghe)** x86_64（与 linux 套件同机）
- 轮次：2026-09-30（初版）/ 2026-10-04（修复版复检，代码含 C6 生成引擎降级链修复）
- 全程只读：仅临时目录写入（建库 sqlite、报告输出），未做注入、锁屏、激活、装包或系统配置变更

## 2026-09-30：原生 embedding 端到端（成功路径）

- openKylin AI 子系统 socket 连通，模型 `ensemble-embd_gte-base_uint8-text` **dim=768** 加载成功
- 原生 768 维 embedding 端到端跑通
- 对应 `ARCHITECTURE.md` 0.2.0 完成项「接入 openKylin AI SDK 原生端侧向量化（真机验证过 embedding 768维）」

## 2026-10-04 复检：C6 生成引擎降级链

- **引擎选择正确**：向量化引擎=`openkylin-aisdk`（SDK 识别正常）；生成引擎=`extractive`
  （`AISDKGenerator._answer_implemented` 门生效——AI SDK 文本生成未实现时不遮蔽 gateway/抽取式）
- **报告结构完整**：画像判定 / 引擎选择 / 管线统计 / 检索命中 / 回答 / 调优建议，无 KeyError
- **对照 `--no-native`**（纯轻量引擎）：问答成功并**带引用来源**（命中 `rag-basics.md`）
- **观测到的环境限制**：首次跑走原生 SDK 路径时，向量质量偏低（openKylin AI runtime
  批量向量化超时，与 9-30 日志 `errCode 24 Timeout` 同源），抽取式兜底输出
  「未在知识库中检索到与问题直接相关的内容」；**降级链本身工作正常**（未崩溃、未
  返回错误数据，正确降级）。

## 结论

- C6 代码缺陷（生成引擎遮蔽 gateway）已修复，并在真机复检通过
- `ARCHITECTURE.md:55` 的「真机验证过 embedding 768维」与 10-04 的超时观测**不冲突**：
  均为真实观测——前者为成功路径证据（9-30），后者为环境相关超时记录（10-04）。
  该现象**环境相关、非确定性**（同一台机器两次运行结果不同），不改变 0.2.0 完成项
  的成立性。
