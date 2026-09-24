---
name: ukui-power
description: Control openKylin UKUI power management: battery level queries, charging status, power mode switching (performance/balanced/energy-saving), lid close action, screen-off/sleep timeouts, and low-battery policies.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Power Management

Manage power via D-Bus `org.ukui.Framework.Devices.Power`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Power
```

## Battery Level and Battery Info

### Query the battery percentage
```
METHOD org.ukui.Framework.Devices.Power.BatteryPercentage
```

### Query the charging status
```
METHOD org.ukui.Framework.Devices.Power.GetBatteryState
```
Return values: 0 = unknown, 1 = charging, 2 = discharging, 3 = empty, 4 = full, 5 = about to charge, 6 = about to disconnect

### Available remaining time (seconds)
```
METHOD org.ukui.Framework.Devices.Power.TimeToEmpty
```

### Time to full charge (seconds)
```
METHOD org.ukui.Framework.Devices.Power.TimeToFull
```

### Whether a battery is present
```
METHOD org.ukui.Framework.Devices.Power.IsBatteryPresent
```

### Whether a lid is present (laptop)
```
METHOD org.ukui.Framework.Devices.Power.IsLid
```

## Power Modes

### Query the current power mode
```
METHOD org.ukui.Framework.Devices.Power.GetPowerMode
```
Return values: 0 = performance, 1 = balanced, 2 = energy-saving

### Switch the power mode
```
METHOD org.ukui.Framework.Devices.Power.SetPowerMode uint32:{mode}
```
Examples:
- Performance: `... --method org.ukui.Framework.Devices.Power.SetPowerMode 0`
- Balanced: `... --method org.ukui.Framework.Devices.Power.SetPowerMode 1`
- Energy-saving: `... --method org.ukui.Framework.Devices.Power.SetPowerMode 2`

## Power Button and Lid

### Query/set the power button action
```
METHOD GetPowerButtonAction
METHOD SetPowerButtonAction string:{action}
```
Valid values: `"interactive"` (ask), `"blank"` (turn off the screen), `"suspend"` (suspend), `"hibernate"` (hibernate), `"shutdown"` (shut down)

### Query/set the lid close action
```
METHOD GetLidCloseAction
METHOD SetLidCloseAction string:{action}
```
Valid values: `"nothing"` (do nothing), `"blank"` (turn off the screen), `"suspend"` (suspend), `"hibernate"` (hibernate), `"shutdown"` (shut down)

## Screen-off and Sleep Timeouts

### Screen-off timeout on AC power (seconds)
```
METHOD GetScreenTimeoutOnAC
METHOD SetScreenTimeoutOnAC uint32:{seconds}
```
Common values: 300 (5 minutes), 600 (10 minutes), 1200 (20 minutes)

### Screen-off timeout on battery power (seconds)
```
METHOD GetScreenTimeoutOnDC
```

### Sleep timeout on AC power (seconds)
```
METHOD GetSleepComputerTimeOnAC
```

## Low-battery Policies

### Query/set the low-battery action
```
METHOD GetLowBatteryAction
```

### Query/set the low-battery threshold (percentage)
```
METHOD GetLowBatteryActionThreshold
```

### Query/set the low-battery notification threshold (percentage)
```
METHOD GetLowBatteryNotifyThreshold
```

## AC/DC Power Policies

```
METHOD GetACPowerPolicy
METHOD GetDCPowerPolicy
```
Return values: 0 = performance, 1 = balanced, 2 = energy-saving

## Miscellaneous

### Whether to show the remaining time
```
METHOD IsShowLeftTime
```

## Usage Examples

- "How much battery is left"
- "Is it charging"
- "How long will it last"
- "Switch to performance mode" / "Power-saving mode"
- "Change the lid close action to suspend"
- "Turn off the screen after 5 minutes when plugged in"
- "Hibernate automatically when the battery drops below 10%"
