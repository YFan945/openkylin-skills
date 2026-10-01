# openkylin-rag-builder 运行记录模板

> 用于记录每次端到端运行的证据，作为参赛演示/复现材料。复制本文件到 `records/` 并按实填写。

## 1. 环境

| 项 | 值 |
|---|---|
| openKylin 版本 |  |
| 系统架构 | x86_64 / ARM64 / RISC-V / LoongArch |
| 内核 | `uname -r -m` |
| AI SDK | 已装 / 未装（路线②轻量） |
| Astron Agent / SkillHub | 部署方式与版本 |
| 运行目录 | （隔离目录） |

## 2. 输入

- 数据来源: 
- 用途/问题: 

## 3. 运行命令

```bash
python3 main.py --mode full --data <数据目录> --query "<问题>" --out ../reports
```

## 4. 结果

- 用户画像: ordinary / advanced（guidance: full/terse）
- 向量引擎: lightweight / openkylin-aisdk
- 生成引擎: extractive / openkylin-aisdk
- 文档数 / 分块数: 
- 命中 top-k 与分数:
  1. ...
- 回答:
  ```
  ...
  ```
- 引用来源: 
- 覆盖率/质量: 

## 5. 证据

- 报告路径: `reports/rag-builder-<时间戳>.md`
- 截图: （RPA 取证图 / grim 报告截图）

## 6. 备注

- 遇到的问题与解决:
- 下一步调优建议:
