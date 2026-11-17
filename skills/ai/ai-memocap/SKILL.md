# 忆时（忆时记忆系统）— AI 类人记忆

## 技能描述

忆时是类人记忆系统——让 AI 拥有会遗忘、会联想、会涌现、会封存的记忆。核心命令经 `memory_core.py` CLI，走混合检索（BM25 关键词 + 向量语义 RRF）、去重合并、遗忘曲线、情绪锚定；提供记忆可视化（全景 + 网状记忆图谱）与时间胶囊。数据与脚本共享于本机 `~/.local/share/忆时/`，多工具双栖共用同一份记忆库。

## 使用场景

- 用户问"我记得上次…"、"我说过…"、要上下文关联、触发闪回 → 检索记忆
- 有价值信息（决策/偏好/任务/情绪/时间节点）出现 → 主动存储
- 用户想看记忆全貌（"看看记了啥"）或人物画像
- 过往记忆封存为时间胶囊，到期解锁

## 触发词

忆时、记忆检索、时间胶囊、记忆胶囊、回想、回忆、我说过、我记得、记住、recall、remember

## 安装与前置

忆时引擎随 dsh-yishi 插件（npm `@fslong/dsh-yishi`）分发，或在 `~/.local/share/忆时/` 手动搭建。**启始三检**，缺一不可：

1. `MEMO_DIR` 环境变量已设——否则脚本路径错、数据错存
2. 数据目录 `~/.local/share/忆时/data` 存在且可写
3. `python3` 可用，`memory_core.py` 能运行

若 `memory_core.py` 缺失，先安装引擎：`npm i -g @fslong/dsh-yishi`（或 clone dsh-yishi 仓库，运行后脚本自动同步至 `~/.local/share/忆时/scripts/`）。依赖向量模型 `bge-base-zh-v1.5`（missing 时 store/recall 自动降级为关键词检索）。

## 命令速查

```bash
LOCAL_BASE=~/.local/share/忆时
YISHI=$LOCAL_BASE/scripts/memory_core.py
MEMO_DIR=$LOCAL_BASE/data

# store：内容为【位置参数放最后】（无 --content/--tags），关键字用 --keywords；title ≤10 字自动生成，可 --title 覆盖
python3 $YISHI store --type <decision|task|preference|emotion|context|time|skill> --keywords "k1,k2" --emotion <0-1> "[完整内容]"

# recall：检索/核实
python3 $YISHI recall "关键词" --limit 5

# 其余子命令：forget 删除 | stats 统计 | export 导出 | recover 恢复 | capsule 时间胶囊
# 可视化：python3 $LOCAL_BASE/scripts/viz/viz.py（记忆全景 HTML）
# 记忆图谱：python3 $LOCAL_BASE/scripts/viz/mindmap.py（网状力导向图，~300 节点网络）
# 人物画像：python3 $LOCAL_BASE/scripts/viz/profile.py
```

## 执行流程

### 1. 每言必检（言必检）

用户每句话先 `recall` 检索记忆再作答。检索空则换词扩大再试，同义/情绪态/时序皆试，三组仍空方报"无记忆"。不检不答，检而再检。

### 2. 主动存储（值必存）

有价值信息（决策/偏好/任务/情绪/时间/上下文）不等用户言"记住"即主动留存。存后立即 `recall` 核实。存储内容**不可压缩**——按【前因】【行为】【后果】三要素，答得出"为何"与"何如"、三月后重读自能理解方存。

### 3. 存必告

存则告"已录"（指明类型），不存亦告"无甚要紧"，不沉默。

### 4. 可视化与画像

- 记忆全景：运行 `viz.py`，生成 `~/Desktop/忆时记忆全景.html`
- 记忆图谱：运行 `mindmap.py`，生成网状力导向图谱（关系簇 + 孤立记忆，节点点击看详情）
- 人物画像：先问署名，运行 `profile.py` 取素材，按结构撰写画像

## 参考

细册与扩展命令见 `references/` 目录；或读 `~/.local/share/忆时/docs/modules/`（检索存储、快捷命令、可视化画像、归档梳理等）。渐进式披露——遇场景才读对应章节，勿一次全读。
