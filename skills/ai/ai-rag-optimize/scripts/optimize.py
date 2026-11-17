#!/usr/bin/env python3
"""optimize.py — RAG 优化方案推荐

根据用户描述的症状，给出对应的优化手段和参数建议。
用法: python3 optimize.py --symptom "答非所问"
"""
import sys

REMEDIES = {
    "答非所问": {
        "check": "先跑 diagnose.py 看召回结果——引用的chunk对吗？",
        "fix": [
            "1. 如果召回的chunk和问题无关 → 加 BM25 关键词路，用 RRF 融合",
            "2. 如果chunk对但LLM答错 → 检查prompt是否要求'仅基于检索结果回答'",
            "3. 降低 temperature 到 0.1-0.3",
        ],
    },
    "召回率低": {
        "check": "检查 diagnose.py 输出——零命中还是命中太少？",
        "fix": [
            "1. 零命中 → Query改写：用LLM把模糊问题改写成更具体的检索query",
            "2. 命中少 → 多路召回：原query+改写query+关键词提取，三路结果RRF合并",
            "3. 专业术语场景 → 加BM25，纯向量对精确术语召回差",
        ],
    },
    "chunk切不好": {
        "check": "看 diagnose.py 的chunk长度统计",
        "fix": [
            "1. chunk太小(<200字) → chunk_size 512→1024, overlap 10%→20%",
            "2. chunk太大(>1500字) → chunk_size 1024→500",
            "3. 代码块被切 → separators 加 ``` 保护",
            "4. Markdown按标题切 → 用递归切分先按## 再按段落",
        ],
    },
    "幻觉": {
        "check": "回答内容是否和引用chunk矛盾？",
        "fix": [
            "1. Prompt加约束：'仅基于参考资料回答，资料中没有的不要编造'",
            "2. temperature 降到 0.1-0.3",
            "3. 要求LLM标注每条信息的来源chunk编号",
            "4. 相似度低于阈值(如0.3)直接回答'未找到相关信息'",
            "5. 生成后加自校验：让LLM检查每条声明是否在参考资料中有依据",
        ],
    },
    "混合检索权重": {
        "check": "不需要手动调权重",
        "fix": [
            "推荐用 RRF（Reciprocal Rank Fusion）替代固定权重",
            "RRF: score = Σ 1/(k+rank), k=60",
            "固定权重(BM25 0.4/向量 0.6)只在验证集上调过才用",
            "不同query最优权重不同，RRF更稳健",
        ],
    },
    "rerank": {
        "check": "粗排Top-20里有正确答案但没排到前面？",
        "fix": [
            "1. 粗排用Bi-Encoder(快但粗)，召回Top-20",
            "2. 精排用Cross-Encoder(慢但准)，对Top-20重新打分",
            "3. 精排后取Top-5给LLM",
            "4. 开源模型: bge-reranker-v2-m3(中文推荐)",
        ],
    },
    "top-k": {
        "check": "top_k设多少？",
        "fix": [
            "1. 无Rerank: top_k=5-10",
            "2. 有Rerank: 粗排top_k=20, 精排取5",
            "3. top_k太小(3)→漏召回; 太大(20)→噪声干扰LLM",
        ],
    },
}

def main():
    if len(sys.argv) < 3 or sys.argv[1] != "--symptom":
        print("用法: python3 optimize.py --symptom <症状>")
        print(f"可选症状: {', '.join(REMEDIES.keys())}")
        sys.exit(1)
    symptom = sys.argv[2]
    if symptom not in REMEDIES:
        print(f"未知症状: {symptom}")
        print(f"可选: {', '.join(REMEDIES.keys())}")
        sys.exit(1)
    r = REMEDIES[symptom]
    print(f"=== 症状: {symptom} ===")
    print(f"诊断: {r['check']}")
    print("优化方案:")
    for f in r["fix"]:
        print(f"  {f}")

if __name__ == "__main__":
    main()
