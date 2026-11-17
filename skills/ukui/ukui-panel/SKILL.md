---
name: ukui-panel
description: 配置 openKylin UKUI 任务栏：位置（底部/顶部/左/右）、尺寸（小/中/大）、合并图标、自动隐藏、锁定、多屏显示、托盘、搜索/任务视图按钮。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 任务栏设置

通过 D-Bus `org.ukui.Framework.UI.Panel` 配置任务栏（面板）。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Panel
```

## 位置

### 查询面板位置
```
METHOD GetPanelLocation
```
返回值：0=底部, 1=顶部, 2=左侧, 3=右侧

### 设置面板位置
```
METHOD SetPanelLocation uint32:{location}
```

## 大小

### 查询/设置面板尺寸策略
```
METHOD GetPanelSizePolicy
METHOD SetPanelSizePolicy uint32:{size}
```
- 0 = 小
- 1 = 中
- 2 = 大

## 图标合并

### 查询/设置图标合并策略
```
METHOD GetMergeIcons
METHOD SetMergeIcon uint32:{mode}
```
- 0 = 从不合并
- 1 = 始终合并
- 2 = 窗口满时合并

## 自动隐藏

### 查询/设置自动隐藏
```
METHOD GetPanelAutoHide
METHOD SetPanelAutoHide boolean:{enabled}
```

## 锁定

### 查询/设置面板锁定
```
METHOD GetPanelLockState
METHOD SetPanelLockState boolean:{locked}
```

## 多屏

### 所有屏幕显示面板
```
METHOD GetShowPanelOnAllScreens
METHOD SetShowPanelOnAllScreens boolean:{enabled}
```

### 所有面板显示系统托盘
```
METHOD SetShowSystemTrayOnAllPanels boolean:{enabled}
```

## 任务栏图标

### 图标显示工作区策略
```
METHOD SetTaskBarIconsShowedOn uint32:{scope}
```
- 0 = 仅当前工作区
- 1 = 所有工作区

## 按钮显示

### 显示/隐藏任务视图按钮
```
METHOD SetShowTaskView boolean:{enabled}
```

### 显示/隐藏搜索按钮
```
METHOD SetShowSearch boolean:{enabled}
```

## 使用示例

- "任务栏调大"
- "任务栏自动隐藏"
- "任务栏移到顶部"
- "图标始终合并"
- "锁住任务栏"
- "所有屏幕都显示任务栏"
- "显示搜索和任务视图按钮"
