---
name: ukui-datetime
description: Configure openKylin UKUI date and time: time zone changes, country/region format, calendar type, first day of the week, time format (12/24-hour).
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Date and Time Settings

Configure date and time options through D-Bus `org.ukui.Framework.UI.DateTime`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/DateTime
```

## Time Zone

### Query the current time zone
```
METHOD org.ukui.Framework.UI.DateTime.GetTimeZone
```

### Set the time zone
```
METHOD org.ukui.Framework.UI.DateTime.SetTimeZone string:{timezone}
```
Example: `... --method org.ukui.Framework.UI.DateTime.SetTimeZone "Asia/Shanghai"`
Use IANA time zone database names for the time zone (e.g., `Asia/Shanghai`, `America/New_York`, `Europe/London`).

## Country/Region Format

### Query the current country format
```
METHOD org.ukui.Framework.UI.DateTime.GetFormatCountry
```

### Set the country format
```
METHOD org.ukui.Framework.UI.DateTime.SetFormatCountry string:{locale}
```
Example: `... --method org.ukui.Framework.UI.DateTime.SetFormatCountry "zh_CN"`

## Calendar Type

### Query the current calendar type
```
METHOD org.ukui.Framework.UI.DateTime.GetCalendar
```

### Set the calendar type
```
METHOD org.ukui.Framework.UI.DateTime.SetCalendar string:{calendarType}
```
Example: `"gregorian"` (Gregorian calendar)

## First Day of the Week

### Query the first day of the week
```
METHOD org.ukui.Framework.UI.DateTime.GetFirstDay
```

### Set the first day of the week
```
METHOD org.ukui.Framework.UI.DateTime.SetFirstDay string:{day}
```
Example: `"monday"` / `"sunday"`

## Time Format

### Query the current time format
```
METHOD org.ukui.Framework.UI.DateTime.GetTimeFormat
```

### Set the time format (12/24-hour)
```
METHOD org.ukui.Framework.UI.DateTime.SetTimeFormat string:{format}
```
- `"24h"` — 24-hour format
- `"12h"` — 12-hour format (with AM/PM)

## Usage Examples

- "Change the time zone to Asia/Shanghai"
- "Switch to the 24-hour format"
- "Set the first day of the week to Monday"
- "Change the country format to zh_CN"
