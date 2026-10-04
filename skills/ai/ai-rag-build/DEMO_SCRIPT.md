# ai-rag-build 演示脚本

> 本文件是赛题演示的完整可复现操作流程。
> 在 openKylin 3.0 x86_64 上逐行执行即可重现所有结果。

## 赛题四要素对照

| 组件 | 赛题要求 | 本作品 |
|------|----------|--------|
| 操作系统 | openKylin 2.0+ | openKylin 3.0 (huanghe) x86_64 |
| 智能体平台 | 本地 Astron Agent 开源版 | Docker Compose 本地部署 |
| 技能注册中心 | 本地 SkillHub 开源版 | Docker Compose 本地部署 |
| RPA 能力 | Astron 原生 RPA 引擎 | rag_rpa_entry.py :: main() |

---

## 第一部分：GUI 可视化操作（用户视角）

### 步骤 1：证明在 openKylin 上

```bash
cat /etc/os-release | grep PRETTY_NAME
```
> 录屏展示 UKUI 桌面环境。

### 步骤 2：SkillHub 技能市场

1. 打开 Firefox → `http://localhost:3000`
2. 登录（部署时配置的管理员账号，示例 `admin` / 对应密码）
3. 点左侧「技能市场」→ 搜索 `rag`
4. 展示 `ai-rag-build` 卡片（描述、标签、版本）
5. 点进详情页 → 展示 SKILL.md 说明、文件列表、发布记录

### 步骤 3：Astron Agent 控制台

1. 浏览器新标签 → `http://localhost`（Astron 控制台 Web 入口；`8080` 是 SkillHub API）
2. 登录 Astron 控制台
3. 展示已安装的技能列表中包含 `ai-rag-build`
4. 展示 RPA 工作流中调用该技能的节点

### 步骤 4：通过 GUI 发起一次对话

在 Astron 对话窗口输入：
> "帮我用 ../samples 目录建个 RAG 知识库，问问 RAG 是什么"

Astron 会自动调用技能的 RPA 入口，跑完整管线，返回结果。

---

## 第二部分：终端验证（开发者视角）

### 步骤 5：确认服务状态

```bash
/opt/system/bin/docker ps --format '{{.Names}} {{.Status}}' | grep -E 'skillhub|astron'
```

### 步骤 6：RPA 入口直接调用

```bash
cd /var/tmp/ai-rag-build/scripts
python3 -c "
import sys; sys.path.insert(0,'.')
from rag_rpa_entry import main
import json
r = main(data='../samples', query='RAG是什么')
print(json.dumps({k:v for k,v in r.items() if k!='answer'}, ensure_ascii=False, indent=2))
"
```

### 步骤 7：普通用户演示

```bash
python3 main.py --mode full --data ../samples --query "RAG是什么" --out /tmp/demo-ordinary --no-native
```

### 步骤 8：高级用户演示

```bash
python3 main.py --mode full --data ../samples --query "混合检索为什么用RRF不固定权重，HNSW怎么调" --out /tmp/demo-advanced --no-native
```

### 步骤 9：展示报告

```bash
cat /tmp/demo-ordinary/rag-builder-*.md | head -50
```

### 步骤 10：测试

```bash
cd /var/tmp/ai-rag-build
python3 -m unittest discover -s tests -p 'test_*.py' 2>&1 | tail -5
```

---

## 内置知识样本（6份）

| 文件 | 覆盖 |
|------|------|
| rag-basics.md | RAG定义、七步链路、vs微调 |
| rag-retrieval.md | 向量原理、HNSW/IVF/PQ、RRF、Rerank、Chunk |
| rag-advanced.md | 幻觉六策略、优化、Agentic RAG |
| rag-hallucination.md | 幻觉类型与评估 |
| openkylin-system.md | 系统操作、AI子系统 |
| openkylin-network.md | 网络配置 |