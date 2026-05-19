---
name: ukui-datetime
description: 设置 openKylin UKUI 日期时间：时区更改、国家/地区格式、日历类型、一周第一天、时间格式（12/24 小时制）。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 日期时间设置

通过 D-Bus `org.ukui.Framework.UI.DateTime` 设置日期时间选项。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime
```

## 时区

### 查询当前时区
```
METHOD org.ukui.Framework.UI.DateTime.GetTimeZone
```

### 设置时区
```
METHOD org.ukui.Framework.UI.DateTime.SetTimeZone string:{timezone}
```
例：`... --method org.ukui.Framework.UI.DateTime.SetTimeZone "Asia/Shanghai"`
时区名称使用 IANA 时区数据库名称（如 `Asia/Shanghai`、`America/New_York`、`Europe/London`）。

## 国家/地区格式

### 查询当前国家格式
```
METHOD org.ukui.Framework.UI.DateTime.GetFormatCountry
```

### 设置国家格式
```
METHOD org.ukui.Framework.UI.DateTime.SetFormatCountry string:{locale}
```
例：`... --method org.ukui.Framework.UI.DateTime.SetFormatCountry "zh_CN"`

## 日历类型

### 查询当前日历类型
```
METHOD org.ukui.Framework.UI.DateTime.GetCalendar
```

### 设置日历类型
```
METHOD org.ukui.Framework.UI.DateTime.SetCalendar string:{calendarType}
```
例：`"gregorian"`（公历）

## 一周第一天

### 查询一周第一天
```
METHOD org.ukui.Framework.UI.DateTime.GetFirstDay
```

### 设置一周第一天
```
METHOD org.ukui.Framework.UI.DateTime.SetFirstDay string:{day}
```
例：`"monday"` / `"sunday"`

## 时间格式

### 查询当前时间格式
```
METHOD org.ukui.Framework.UI.DateTime.GetTimeFormat
```

### 设置时间格式（12/24 小时制）
```
METHOD org.ukui.Framework.UI.DateTime.SetTimeFormat string:{format}
```
- `"24h"` — 24小时制
- `"12h"` — 12小时制（带 AM/PM）

## 使用示例

- "时区改成 Asia/Shanghai"
- "换成 24 小时制"
- "一周第一天改成周一"
- "国家格式改成 zh_CN"
