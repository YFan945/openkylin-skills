---
name: ukui-volume
description: Control openKylin UKUI audio: output volume, mute, microphone volume, and output/input device switching. Operates PulseAudio/PipeWire via D-Bus.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Audio Control

Control audio via D-Bus `org.ukui.Framework.Devices.Audio`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Audio
```

## Output Volume

### Query the current output volume
```
METHOD org.ukui.Framework.Devices.Audio.getSinkVolume
```

### Set the output volume (0-100)
```
METHOD org.ukui.Framework.Devices.Audio.setSinkVolume uint32:{volume}
```
Example: `... --method org.ukui.Framework.Devices.Audio.setSinkVolume 60`

### Mute/unmute
```
METHOD org.ukui.Framework.Devices.Audio.setSinkMute boolean:{muted}
```
- `true` = mute
- `false` = unmute

### Query the mute status
```
METHOD org.ukui.Framework.Devices.Audio.getSinkMute
```

## Output Device

### Query the current output device
```
METHOD org.ukui.Framework.Devices.Audio.getSinkDevice
```

### Switch the output device
```
METHOD org.ukui.Framework.Devices.Audio.setSinkDevice string:{deviceName} string:{port}
```
Example: `... --method org.ukui.Framework.Devices.Audio.setSinkDevice "alsa_output.pci-0000_00_1f.3.analog-stereo" "analog-output-speaker"`

## Microphone

### Query the microphone volume
```
METHOD org.ukui.Framework.Devices.Audio.getSourceVolume
```

### Set the microphone volume (0-100)
```
METHOD org.ukui.Framework.Devices.Audio.setSourceVolume uint32:{volume}
```

### Mute/unmute the microphone
```
METHOD org.ukui.Framework.Devices.Audio.setSourceMute boolean:{muted}
```

## Usage Examples

- "Set the volume to 40"
- "Mute" / "Unmute"
- "Mute the microphone"
- "Set the microphone to 50"
- "Switch the output to the speakers"
