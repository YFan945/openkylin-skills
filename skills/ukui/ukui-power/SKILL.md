---
name: ukui-power
description: 控制 openKylin UKUI 电源管理：电量查询、充电状态、电源模式切换（性能/平衡/节能）、合盖动作、息屏/睡眠时间、低电量策略。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 电源管理

通过 D-Bus `org.ukui.Framework.Devices.Power` 管理电源。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Power
```

## 电量与电池信息

### 查询电量百分比
```
METHOD org.ukui.Framework.Devices.Power.BatteryPercentage
```

### 查询充电状态
```
METHOD org.ukui.Framework.Devices.Power.GetBatteryState
```
返回值：0=未知, 1=充电中, 2=放电中, 3=空, 4=充满, 5=准备充, 6=准备断

### 可用剩余时间（秒）
```
METHOD org.ukui.Framework.Devices.Power.TimeToEmpty
```

### 充满所需时间（秒）
```
METHOD org.ukui.Framework.Devices.Power.TimeToFull
```

### 是否有电池
```
METHOD org.ukui.Framework.Devices.Power.IsBatteryPresent
```

### 是否有盖子（笔记本）
```
METHOD org.ukui.Framework.Devices.Power.IsLid
```

## 电源模式

### 查询当前电源模式
```
METHOD org.ukui.Framework.Devices.Power.GetPowerMode
```
返回值：0=性能, 1=平衡, 2=节能

### 切换电源模式
```
METHOD org.ukui.Framework.Devices.Power.SetPowerMode uint32:{mode}
```
例：
- 性能：`... --method org.ukui.Framework.Devices.Power.SetPowerMode 0`
- 平衡：`... --method org.ukui.Framework.Devices.Power.SetPowerMode 1`
- 节能：`... --method org.ukui.Framework.Devices.Power.SetPowerMode 2`

## 电源键与合盖

### 查询/设置电源键动作
```
METHOD GetPowerButtonAction
METHOD SetPowerButtonAction string:{action}
```
可选值：`"interactive"`(询问), `"blank"`(息屏), `"suspend"`(睡眠), `"hibernate"`(休眠), `"shutdown"`(关机)

### 查询/设置合盖动作
```
METHOD GetLidCloseAction
METHOD SetLidCloseAction string:{action}
```
可选值：`"nothing"`(无), `"blank"`(息屏), `"suspend"`(睡眠), `"hibernate"`(休眠), `"shutdown"`(关机)

## 息屏与睡眠时间

### 插电息屏时间（秒）
```
METHOD GetScreenTimeoutOnAC
METHOD SetScreenTimeoutOnAC uint32:{seconds}
```
常用值：300(5分钟), 600(10分钟), 1200(20分钟)

### 电池息屏时间（秒）
```
METHOD GetScreenTimeoutOnDC
```

### 插电睡眠时间（秒）
```
METHOD GetSleepComputerTimeOnAC
```

## 低电量策略

### 查询/设置低电量动作
```
METHOD GetLowBatteryAction
```

### 查询/设置低电量阈值（百分比）
```
METHOD GetLowBatteryActionThreshold
```

### 查询/设置低电量通知阈值（百分比）
```
METHOD GetLowBatteryNotifyThreshold
```

## AC/DC 电源策略

```
METHOD GetACPowerPolicy
METHOD GetDCPowerPolicy
```
返回值：0=性能, 1=平衡, 2=节能

## 其他

### 是否显示剩余时间
```
METHOD IsShowLeftTime
```

## 使用示例

- "还有多少电"
- "在充电吗"
- "还能用多久"
- "切到性能模式" / "省电模式"
- "合盖改成睡眠"
- "插电时5分钟息屏"
- "电量低于10%自动休眠"
