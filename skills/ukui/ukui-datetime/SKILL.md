# 日期时间 (DateTime) 对话测试

## 测试流程

### 1. 查时区
> 现在什么时区

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.GetTimeZone
```

### 2. 设置时区
> 时区改成亚洲上海

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.SetTimeZone "Asia/Shanghai"
```

### 3. 查国家格式
> 当前国家格式

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.GetFormatCountry
```

### 4. 设置国家格式
> 国家格式改成zh_CN

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.SetFormatCountry "zh_CN"
```

### 5. 日历类型
> 日历类型是什么

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.GetCalendar

gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.SetCalendar "gregorian"
```

### 6. 一周第一天
> 一周第一天是周几

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.GetFirstDay

gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.SetFirstDay "monday"
```

### 7. 时间格式
> 现在是12小时还是24小时制

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.GetTimeFormat

gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.SetTimeFormat "24h"

gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime \
  --method org.ukui.Framework.UI.DateTime.SetTimeFormat "12h"
```

---

## 完整对话样例

**你**: 时区改成 Asia/Shanghai
**誩**: ✅ 时区已更改

**你**: 换成24小时制
**誩**: ✅ 已设为24小时制

**你**: 一周第一天改成周一
**誩**: ✅ 已设为周一
