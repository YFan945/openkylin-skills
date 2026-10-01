# ai-rag-build 杩愯璁板綍妯℃澘

> 鐢ㄤ簬璁板綍姣忔绔埌绔繍琛岀殑璇佹嵁锛屼綔涓哄弬璧涙紨绀?澶嶇幇鏉愭枡銆傚鍒舵湰鏂囦欢鍒?`records/` 骞舵寜瀹炲～鍐欍€?
## 1. 鐜

| 椤?| 鍊?|
|---|---|
| openKylin 鐗堟湰 |  |
| 绯荤粺鏋舵瀯 | x86_64 / ARM64 / RISC-V / LoongArch |
| 鍐呮牳 | `uname -r -m` |
| AI SDK | 宸茶 / 鏈锛堣矾绾库憽杞婚噺锛?|
| Astron Agent / SkillHub | 閮ㄧ讲鏂瑰紡涓庣増鏈?|
| 杩愯鐩綍 | 锛堥殧绂荤洰褰曪級 |

## 2. 杈撳叆

- 鏁版嵁鏉ユ簮: 
- 鐢ㄩ€?闂: 

## 3. 杩愯鍛戒护

```bash
python3 main.py --mode full --data <鏁版嵁鐩綍> --query "<闂>" --out ../reports
```

## 4. 缁撴灉

- 鐢ㄦ埛鐢诲儚: ordinary / advanced锛坓uidance: full/terse锛?- 鍚戦噺寮曟搸: lightweight / openkylin-aisdk
- 鐢熸垚寮曟搸: extractive / openkylin-aisdk
- 鏂囨。鏁?/ 鍒嗗潡鏁? 
- 鍛戒腑 top-k 涓庡垎鏁?
  1. ...
- 鍥炵瓟:
  ```
  ...
  ```
- 寮曠敤鏉ユ簮: 
- 瑕嗙洊鐜?璐ㄩ噺: 

## 5. 璇佹嵁

- 鎶ュ憡璺緞: `reports/rag-builder-<鏃堕棿鎴?.md`
- 鎴浘: 锛圧PA 鍙栬瘉鍥?/ grim 鎶ュ憡鎴浘锛?
## 6. 澶囨敞

- 閬囧埌鐨勯棶棰樹笌瑙ｅ喅:
- 涓嬩竴姝ヨ皟浼樺缓璁?
