---
name: ai-rag-build
description: 涓€鍙ヨ瘽銆岀敤浠€涔堟暟鎹?鐢ㄥ湪浠€涔堟柟闈€嶅嵆鍙湪 openKylin 涓婄鍒扮鏋勫缓鏈湴 RAG 鐭ヨ瘑搴擄細閲囬泦鈫掓櫤鑳藉垎鍧椻啋鍘熺敓 AI SDK 768缁村悜閲忓寲鈫抯qlite寤哄簱鈫払M25+鍚戦噺鍙岃矾鍙洖鈫扲RF铻嶅悎鈫掑甫寮曠敤鏉ユ簮鐨勯棶绛斺啋Markdown鎶ュ憡銆傝嚜鍔ㄦ寜鐢ㄦ埛姘村钩锛堟櫘閫?楂樼骇锛夊垎绾у紩瀵硷紝楂樼骇鐢ㄦ埛鍙洿鎺ユ敞鍏?chunk/overlap/top_k/RRF鏉冮噸绛夊弬鏁帮紝鏀寔HNSW/IVF/PQ銆丷erank銆佸够瑙夊鐞嗐€丄gentic RAG銆佺煡璇嗗浘璋卞璺崇瓑杩涢樁涓婚銆傚師鐢熸ā鍨嬫湭灏辩华鏃惰嚜鍔ㄩ檷绾т负闆朵緷璧栬交閲忓紩鎿庯紝浠讳綍 openKylin 鏈哄櫒閮借兘璺戦€氥€傚綋鎻愬埌鎼缓鐭ヨ瘑搴撱€丷AG銆佹枃妗ｉ棶绛斻€佹湰鍦板悜閲忔绱€乪mbedding銆佸垎鍧楃瓥鐣ャ€丅M25+鍚戦噺娣峰悎鍙洖銆丷RF銆丷erank銆佸够瑙夊鐞嗐€佺煡璇嗗浘璋便€乷penKylin AI SDK 鍚戦噺鍖栨椂浣跨敤銆?metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["python3"]
x-astron-category: ai
x-astron-runtime: linux
---

# ai-rag-build

> 涓€鍙ヨ瘽銆岀敤浠€涔堟暟鎹?鐢ㄥ湪浠€涔堟柟闈€嶅嵆鍙湪 openKylin 涓婄鍒扮鏋勫缓鏈湴 RAG 鐭ヨ瘑搴?> 鍒嗙被锛歴kills/ai 路 鏋舵瀯锛歺86_64 / ARM64 路 璁稿彲锛歁ulanPSL-2.0

## 鎶€鑳芥弿杩?
鐢ㄦ埛鍙渶鐢ㄤ竴鍙ヨ瘽璇存槑銆?*鐢ㄤ粈涔堟暟鎹?+ 鐢ㄥ湪浠€涔堟柟闈?*銆嶏紝鎶€鑳藉嵆鍙湪 openKylin 涓婂畬鎴?**閲囬泦 鈫?鍒嗗潡 鈫?鍚戦噺鍖?鈫?寤哄簱 鈫?鍙岃矾鍙洖 鈫?闂瓟 鈫?鎶ュ憡** 鐨勫畬鏁?RAG 鏋勫缓娴佺▼锛?骞惰嚜鍔ㄦ寜鐢ㄦ埛姘村钩锛堟櫘閫?楂樼骇锛夊垎绾у紩瀵硷紝缁欏嚭姣忎竴姝ョ殑閰嶇疆鐞嗙敱涓庤皟浼樺缓璁€?
鍚戦噺鍖栦笌鏂囨湰鐢熸垚**棣栭€?openKylin 鍘熺敓 AI SDK 绔晶妯″瀷**锛?68 缁?gte-base锛岄浂浜戠渚濊禆锛夛紝
褰撶幆澧冩湭瀹夎 AI SDK 鏃惰嚜鍔ㄩ檷绾т负杞婚噺鏈湴寮曟搸锛圔M25 + 瀛楃 n-gram 鍚戦噺锛岄浂绯荤粺渚濊禆锛夛紝
淇濊瘉浠讳綍 openKylin 鏈哄櫒閮借兘绔埌绔窇閫氥€?
## 浣跨敤鍦烘櫙

- 鎶?openKylin 瀹樻柟鏂囨。 / 绀惧尯璧勬枡 / 鏈湴绗旇寤烘垚鍙棶绛旂殑鐭ヨ瘑搴?- 涓虹壒瀹氳蒋浠跺寘銆侀厤缃€佽繍缁?FAQ 鎼缓妫€绱㈤棶绛斿姪鎵?- RAG 瀛︿範涓庨潰璇曞鑰冿細鍐呯疆 5 浠?RAG 鐭ヨ瘑鏍锋湰
- 涓洪珮绾х敤鎴锋彁渚涘彲娉ㄥ叆鍙傛暟鐨勮繘闃?RAG 鎼缓
- 锛堝彲閫夛級浠庢枃妗ｆ娊鍙栧疄浣?鍏崇郴涓夊厓缁勶紝鏋勫缓鐭ヨ瘑鍥捐氨鍋氬璺虫帹鐞?
## 瑙﹀彂璇?
RAG銆佺煡璇嗗簱銆佸悜閲忔绱€乪mbedding銆佹枃妗ｉ棶绛斻€佹贩鍚堟绱€丅M25銆丷RF銆丷erank銆乧hunk鍒嗗潡銆佺煡璇嗗浘璋便€佹湰鍦伴儴缃层€乷penKylin AI SDK

## 鐩爣鐢ㄦ埛

- **鏅€氱敤鎴?*锛氫笉鎳?RAG 鎶€鏈紝涓€鍙ヨ瘽璇存槑鏁版嵁涓庣敤閫斿嵆鍙紝鎶€鑳界粰榛樿棰勮骞跺叏绋嬭瑙?- **楂樼骇鐢ㄦ埛**锛氭弿杩颁腑甯︽妧鏈弬鏁帮紙chunk/embedding/RRF/HNSW/Rerank/鐭ヨ瘑鍥捐氨锛夛紝鎶€鑳借В鏋愭敞鍏ャ€佹牎楠屽苟缁欐妧鏈骇璇婃柇

## 渚濊禆鎶€鑳?
鏃犲閮ㄦ妧鑳戒緷璧栥€備粎闇€ python3锛坰tdlib锛岄浂绗笁鏂瑰寘锛夈€?鍙€夊寮猴細openKylin AI SDK锛坙ibkylin-coreai-embedding-dev锛夋彁渚涘師鐢?768 缁村悜閲忋€?
## 鍙屼汉鏍艰嚜閫傚簲鍏ュ彛锛坕ntake锛?
鐢ㄦ埛杈撳叆 鈫?鍒ゅ畾 persona 鈫?浜у嚭缁撴瀯鍖?`project_spec` 涓庡紩瀵兼繁搴?`guidance_depth`锛?
| 缁村害 | 鏅€氱敤鎴凤紙ordinary锛?| 楂樼骇鐢ㄦ埛锛坅dvanced锛?|
|---|---|---|
| 鍏稿瀷杈撳叆 | "鎴戞湁涓€鍫?openKylin 鏂囨。锛屾兂鍋氫釜鍔╂墜鍥炵瓟閰嶇疆闂" | "chunk 512 閲嶅彔 64锛孊M25 0.4/鍚戦噺 0.6锛宼op_k 5锛屾贩鍚堟绱㈢敤RRF" |
| 鍒ゅ畾渚濇嵁 | 浠呮暟鎹?鐢ㄩ€旓紝鎶€鏈瘝 <2 | 鍑虹幇 鈮? 涓妧鏈叧閿瘝锛?0+ 璇嶈〃锛?|
| 閰嶇疆鏉ユ簮 | 榛樿棰勮锛坧resets锛?| 娉ㄥ叆鐢ㄦ埛鍙傛暟 + 鍚堟硶鎬ф牎楠?|
| 寮曞娣卞害 | `full`锛堥€愭璁茶В锛?| `terse`锛堣烦杩囧熀纭€锛岀粰杩涢樁璇婃柇锛?|

## 鎵ц娴佺▼

```
杈撳叆銆屾暟鎹?+ 鐢ㄩ€斻€嶄竴鍙ヨ瘽
   鈫?[1] intake  鍙屼汉鏍煎垽瀹氾紝浜у嚭 project_spec
   鈫?[2] collect 閲囬泦鏂囨。锛堢洰褰?鏂囦欢锛?   鈫?[3] chunk   鏅鸿兘鍒嗗潡锛堟爣棰?姝ｆ枃缁撴瀯 + overlap 10-20%锛?   鈫?[4] embed   鍚戦噺鍖栵紙棣栭€?openKylin AI SDK 768缁达紱鏈闄嶇骇杞婚噺锛?   鈫?[5] store   鏈湴寤哄簱锛坰qlite3锛氭枃鏈?鍚戦噺+鍏冩暟鎹級
   鈫?[6] retrieve 鍙岃矾鍙洖 BM25 + 鍚戦噺浣欏鸡锛圧RF 铻嶅悎锛屾潈閲嶅彲璋冿級
   鈫?[7] answer  鐢熸垚寮忓洖绛旓紙棣栭€?AI SDK 鏂囨湰鐢熸垚锛涙湭瑁呴檷绾ф娊鍙栧紡锛岄檮寮曠敤鏉ユ簮锛?   鈫?[8] report  Markdown 鎶ュ憡锛堢敾鍍?寮曟搸/缁熻/鍛戒腑鍒嗗潡/鍥炵瓟/鏉ユ簮/璋冧紭寤鸿锛?   鈫?RPA 灞?   Astron RPA 鑷姩椹卞姩锛氬鍏ユ枃妗ｂ啋寤虹储寮曗啋娴嬭瘯闂瓟鈫掓埅鍥惧彇璇?```

## 鍐呯疆鐭ヨ瘑鏍锋湰锛坰amples/锛?
| 鏂囦欢 | 瑕嗙洊涓婚 |
|------|----------|
| rag-basics.md | RAG瀹氫箟銆佷笁澶х己闄枫€佷竷姝ラ摼璺€乿s寰皟 |
| rag-retrieval.md | 鍚戦噺鍘熺悊銆丄NN(HNSW/IVF/PQ)銆佹贩鍚堟绱?RRF銆丷erank銆丆hunk绛栫暐銆丒mbedding閫夊瀷 |
| rag-advanced.md | 骞昏鍏瓥鐣ャ€佷紭鍖栧洓鎷涖€丄gentic RAG銆佸伐绋嬭惤鍦?|
| rag-hallucination.md | 骞昏绫诲瀷銆佸鐞嗙粍鍚堛€佽瘎浼版寚鏍?RAGAS) |
| openkylin-system.md | 绯荤粺鎿嶄綔銆丄I瀛愮郴缁熴€丏ocker璺緞銆乁KUI宸ュ叿 |

## 渚濊禆涓庡紩鎿?
| 缁勪欢 | 棣栭€夛紙璺嚎鈶狅紝闇€瑁?AI SDK锛?| 闄嶇骇锛堣矾绾库憽锛岄浂瀹夎锛?|
|---|---|---|
| 鍚戦噺鍖?| openKylin AI SDK `text_embedding`锛?68缁?gte-base锛?| 瀛楃 n-gram hashing 鍚戦噺锛?56缁达級 |
| 鏂囨湰鐢熸垚 | openKylin AI SDK `text_generate` / LLM Gateway | 鎶藉彇寮忓洖绛旓紙浠庡懡涓垎鍧楁娊鍙?鏉ユ簮锛?|
| 鍚戦噺搴?| sqlite3 鏈湴鎸佷箙鍖栵紙闆朵緷璧栵級 | 鍚屽乏 |
| RPA | Astron Agent 鍘熺敓 RPA 寮曟搸 | headless 璺戠绾?+ grim 鎴浘鍙栬瘉 |
| 鐭ヨ瘑鍥捐氨 | 鍙€夛細涓夊厓缁勫瓨鍌?鍥鹃亶鍘嗭紙榛樿鍏筹級 | 涓嶅惎鐢?|

## 杈撳叆 / 杈撳嚭

- **杈撳叆**锛歚--mode full --data <鏂囨。鐩綍|鏂囦欢> --query "<闂>" [--out 鎶ュ憡鐩綍]`
- **RPA鍏ュ彛**锛歚rag_rpa_entry.py :: main(data=<dir>, query="<闂>")`
- **杈撳嚭**锛歁arkdown 鎶ュ憡 + 鏈湴绱㈠紩搴?`rag_index.db`

## 蹇€熷紑濮?
```bash
cd scripts
python3 main.py --mode full --data ../samples --query "娣峰悎妫€绱负浠€涔堢敤RRF" --out ../reports
cat ../reports/rag-builder-*.md
```

## 娉ㄦ剰浜嬮」

- AI SDK 绔晶妯″瀷浠?x86 / ARM64 鏋舵瀯锛汻ISC-V / LoongArch 璧伴檷绾у紩鎿?- 鏁忔劅淇℃伅璇峰嬁鍏ュ簱锛汷CR 鎽勫叆鍥剧墖涓哄彲閫夎兘鍔涢粯璁ゅ叧闂?- 鐭ヨ瘑鍥捐氨璺緞榛樿鍏抽棴锛岃 `references/KNOWLEDGE_GRAPH.md`
- 璁稿彲璇侊細MulanPSL-2.0
