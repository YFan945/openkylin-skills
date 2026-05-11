# 特效 (Effect) 对话测试

## 测试流程

### 1. 查透明度
> 窗口透明度多少

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Effects \
  --method org.ukui.Framework.UI.Effect.GetWindowOpacity
```

### 2. 设置透明度
> 透明度调到80

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Effects \
  --method org.ukui.Framework.UI.Effect.SetWindowOpacity 80
```

### 3. 查模糊
> 窗口背景模糊开着吗

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Effects \
  --method org.ukui.Framework.UI.Effect.GetWindowBlur
```

### 4. 设置模糊
> 开启窗口背景模糊

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Effects \
  --method org.ukui.Framework.UI.Effect.SetWindowBlur true
```

### 5. 关闭模糊
> 关闭窗口背景模糊

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Effects \
  --method org.ukui.Framework.UI.Effect.SetWindowBlur false
```

---

## 完整对话样例

**你**: 透明度调到70
**誩**: ✅ 窗口透明度已设为70

**你**: 开启背景模糊
**誩**: ✅ 已开启窗口背景模糊

**你**: 关掉模糊
**誩**: ✅ 已关闭窗口背景模糊
