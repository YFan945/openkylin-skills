# 主题 (Theme) 对话测试

## 测试流程

### 1. 查当前主题
> 现在是什么主题

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetGlobalThemeName

gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetThemeMode

gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetThemeColor

gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetIconThemeName
```

### 2. 查支持的主题列表
> 有哪些主题可用

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetStyleThemeList
```

### 3. 设置全局主题
> 切换到xxx主题

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.SetGlobalThemeName "Light-Seeking"
```

### 4. 深色模式
> 切换到深色模式

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.SetThemeMode 1
```
可选值: 0=浅色, 1=深色, 2=自适应

### 5. 浅色模式
> 切回浅色模式

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.SetThemeMode 0
```

### 6. 自适应模式
> 自适应模式

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.SetThemeMode 2
```

### 7. 设置强调色
> 强调色改成蓝色

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.SetThemeColor "#2A88FE"
```

### 8. 图标主题
> 有哪些图标主题

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetIconThemeList
```

> 图标主题换成xxx

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.SetIconThemeName "ukui-icon-theme-default"
```

### 9. 光标主题列表
> 光标主题有哪些

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetCursorThemeList
```

### 10. 声音主题列表
> 声音主题有哪些

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetSoundThemeList
```

### 11. 窗口圆角
> 窗口圆角调到8px

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.SetWindowRadius "8px"
```

### 12. 是否自定义过
> 用户是否自定义过主题

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.IsUserCustomized
```

### 13. 查Qt/GTK风格
> Qt风格 / GTK风格

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetQtStyleName

gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.GetGtkStyleName
```

---

## 完整对话样例

**你**: 切到深色模式
**誩**: ✅ 已切换到深色模式

**你**: 强调色改成蓝色 #2A88FE
**誩**: ✅ 强调色已设为#2A88FE

**你**: 有哪些主题可用
**誩**: Light-Seeking(寻光), HeYin(和印), Classic(启典)

**你**: 换成寻光主题
**誩**: ✅ 已切换到Light-Seeking主题

**你**: 窗口圆角改成8px
**誩**: ✅ 窗口圆角已设为8px

**你**: 图标主题换成ukui-icon-theme-fashion
**誩**: ✅ 图标主题已切换
