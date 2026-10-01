# ai-rag-build 婕旂ず鑴氭湰

> 鏈枃浠舵槸璧涢婕旂ず鐨勫畬鏁村彲澶嶇幇鎿嶄綔娴佺▼銆?> 鍦?openKylin 3.0 x86_64 涓婇€愯鎵ц鍗冲彲閲嶇幇鎵€鏈夌粨鏋溿€?
## 璧涢鍥涜绱犲鐓?
| 缁勪欢 | 璧涢瑕佹眰 | 鏈綔鍝?|
|------|----------|--------|
| 鎿嶄綔绯荤粺 | openKylin 2.0+ | openKylin 3.0 (huanghe) x86_64 |
| 鏅鸿兘浣撳钩鍙?| 鏈湴 Astron Agent 寮€婧愮増 | Docker Compose 鏈湴閮ㄧ讲 |
| 鎶€鑳芥敞鍐屼腑蹇?| 鏈湴 SkillHub 寮€婧愮増 | Docker Compose 鏈湴閮ㄧ讲 |
| RPA 鑳藉姏 | Astron 鍘熺敓 RPA 寮曟搸 | rag_rpa_entry.py :: main() |

---

## 绗竴閮ㄥ垎锛欸UI 鍙鍖栨搷浣滐紙鐢ㄦ埛瑙嗚锛?
### 姝ラ 1锛氳瘉鏄庡湪 openKylin 涓?
```bash
cat /etc/os-release | grep PRETTY_NAME
```
> 褰曞睆灞曠ず UKUI 妗岄潰鐜銆?
### 姝ラ 2锛歋killHub 鎶€鑳藉競鍦?
1. 鎵撳紑 Firefox 鈫?`http://localhost:3000`
2. 鐧诲綍 `admin / ChangeMe!2026`
3. 鐐瑰乏渚с€屾妧鑳藉競鍦恒€嶁啋 鎼滅储 `rag`
4. 灞曠ず `ai-rag-build` 鍗＄墖锛堟弿杩般€佹爣绛俱€佺増鏈級
5. 鐐硅繘璇︽儏椤?鈫?灞曠ず SKILL.md 璇存槑銆佹枃浠跺垪琛ㄣ€佸彂甯冭褰?
### 姝ラ 3锛欰stron Agent 鎺у埗鍙?
1. 娴忚鍣ㄦ柊鏍囩 鈫?`http://localhost:8080`
2. 鐧诲綍 Astron 鎺у埗鍙?3. 灞曠ず宸插畨瑁呯殑鎶€鑳藉垪琛ㄤ腑鍖呭惈 `ai-rag-build`
4. 灞曠ず RPA 宸ヤ綔娴佷腑璋冪敤璇ユ妧鑳界殑鑺傜偣

### 姝ラ 4锛氶€氳繃 GUI 鍙戣捣涓€娆″璇?
鍦?Astron 瀵硅瘽绐楀彛杈撳叆锛?> "甯垜鐢?../data 鐩綍寤轰釜 RAG 鐭ヨ瘑搴擄紝闂棶 RAG 鏄粈涔?

Astron 浼氳嚜鍔ㄨ皟鐢ㄦ妧鑳界殑 RPA 鍏ュ彛锛岃窇瀹屾暣绠＄嚎锛岃繑鍥炵粨鏋溿€?
---

## 绗簩閮ㄥ垎锛氱粓绔獙璇侊紙寮€鍙戣€呰瑙掞級

### 姝ラ 5锛氱‘璁ゆ湇鍔＄姸鎬?
```bash
/opt/system/bin/docker ps --format '{{.Names}} {{.Status}}' | grep -E 'skillhub|astron'
```

### 姝ラ 6锛歊PA 鍏ュ彛鐩存帴璋冪敤

```bash
cd /var/tmp/ai-rag-build/scripts
python3 -c "
import sys; sys.path.insert(0,'.')
from rag_rpa_entry import main
import json
r = main(data='../data', query='RAG鏄粈涔?)
print(json.dumps({k:v for k,v in r.items() if k!='answer'}, ensure_ascii=False, indent=2))
"
```

### 姝ラ 7锛氭櫘閫氱敤鎴锋紨绀?
```bash
python3 main.py --mode full --data ../data --query "RAG鏄粈涔? --out /tmp/demo-ordinary --no-native
```

### 姝ラ 8锛氶珮绾х敤鎴锋紨绀?
```bash
python3 main.py --mode full --data ../data --query "娣峰悎妫€绱负浠€涔堢敤RRF涓嶅浐瀹氭潈閲嶏紝HNSW鎬庝箞璋? --out /tmp/demo-advanced --no-native
```

### 姝ラ 9锛氬睍绀烘姤鍛?
```bash
cat /tmp/demo-ordinary/rag-builder-*.md | head -50
```

### 姝ラ 10锛氭祴璇?
```bash
python3 -m unittest tests.test_rag -v 2>&1 | tail -5
```

---

## 鍐呯疆鐭ヨ瘑鏍锋湰锛?浠斤級

| 鏂囦欢 | 瑕嗙洊 |
|------|------|
| rag-basics.md | RAG瀹氫箟銆佷竷姝ラ摼璺€乿s寰皟 |
| rag-retrieval.md | 鍚戦噺鍘熺悊銆丠NSW/IVF/PQ銆丷RF銆丷erank銆丆hunk |
| rag-advanced.md | 骞昏鍏瓥鐣ャ€佷紭鍖栥€丄gentic RAG |
| rag-hallucination.md | 骞昏绫诲瀷涓庤瘎浼?|
| openkylin-system.md | 绯荤粺鎿嶄綔銆丄I瀛愮郴缁?|
| openkylin-network.md | 缃戠粶閰嶇疆 |
