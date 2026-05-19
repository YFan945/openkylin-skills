# 壁纸 (Background) 对话测试

## 测试流程

### 1. 查当前壁纸
> 当前壁纸是什么

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Wallpaper \
  --method org.ukui.Framework.UI.Background.GetBackgroundFile
```

### 2. 设置壁纸
> 把壁纸换成xxx

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Wallpaper \
  --method org.ukui.Framework.UI.Background.SetBackgroundFile \
  "/usr/share/backgrounds/ukui/default.jpg"
```

### 3. 查壁纸选项
> 壁纸显示方式是什么

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Wallpaper \
  --method org.ukui.Framework.UI.Background.GetBackgroundOption
```

### 4. 查支持的选项
> 壁纸有哪些显示方式

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Wallpaper \
  --method org.ukui.Framework.UI.Background.GetSupportedBackgroundOptions
```

### 5. 设置壁纸选项
> 壁纸改成缩放显示

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Wallpaper \
  --method org.ukui.Framework.UI.Background.SetBackgroundOption "scaled"
```
常见选项: zoomed(缩放), centered(居中), scaled(缩放适应), stretched(拉伸), tiled(平铺)

---

## 完整对话样例

**你**: 壁纸换成/usr/share/backgrounds/ukui/default.jpg
**誩**: ✅ 壁纸已更换

**你**: 显示方式改成居中
**誩**: ✅ 已改为居中显示

**你**: 改回缩放
**誩**: ✅ 已改为缩放显示
