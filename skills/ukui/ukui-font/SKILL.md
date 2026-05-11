# 字体 (Font) 对话测试

## 测试流程

### 1. 查当前字体
> 现在用的什么字体

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Font \
  --method org.ukui.Framework.UI.Font.GetFontFamily

gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Font \
  --method org.ukui.Framework.UI.Font.GetFontSize
```

### 2. 设置字体
> 字体改成 Noto Sans CJK SC

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Font \
  --method org.ukui.Framework.UI.Font.SetFontFamily "Noto Sans CJK SC"
```

### 3. 设置字号
> 字号调到12

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Font \
  --method org.ukui.Framework.UI.Font.SetFontSize 12
```

### 4. 用类型设字号
> 字号改成大号

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Font \
  --method org.ukui.Framework.UI.Font.SetFontSizeWithType "l"
```
可选值: s=10, m=12, l=13.5, xl=15

### 5. 查字号类型
> 当前字号属于哪个档

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Font \
  --method org.ukui.Framework.UI.Font.GetFontSizeWithType
```

---

## 完整对话样例

**你**: 字体改成 Noto Sans CJK SC，字号13.5
**誩**: ✅ 已设置字体和字号13.5

**你**: 字号改成大号(l)
**誩**: ✅ 已设为13.5px(L档)

**你**: 字号改成中号(m)
**誩**: ✅ 已设为12px(M档)
