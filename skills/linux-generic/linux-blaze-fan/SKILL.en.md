# Blaze Fan — Generic EC Fan Speed Control

## Skill Description

A generic EC (Embedded Controller) fan speed control methodology. Brand-independent: it only probes what interfaces the EC exposes — sysfs → EC registers → I/O ports — falling back level by level and using whichever one works. Ships with the exponential-curve control loop script `blaze-fan.sh` and the systemd autostart service `blaze-fan.service`.

## Use Cases

- The user complains about an overheating computer or loud fan noise
- The default system fan policy is too conservative or too aggressive
- Manual fan speed control on EC-sealed machines (most laptops)
- Determining whether the EC fan interface is programmable

## Execution Flow

### Interface Probing (Three-Step Method)

```
① sysfs       ── 最安全，内核封装好
② EC寄存器     ── 次之，直接读写 EC 内存空间
③ I/O端口命令  ── 最底层，裸硬件协议
```

### Step 1: Check sysfs

```bash
# PWM 接口（桌面主板 + 部分笔记本）
find /sys/class/hwmon -name 'pwm*' 2>/dev/null
# 风扇转速输入
find /sys/class/hwmon -name 'fan*_input' 2>/dev/null
# ThinkPad 特殊路径
cat /proc/acpi/ibm/fan 2>/dev/null
# 通用设备树
find /sys/devices -name '*fan*' -type f 2>/dev/null
```

If there is output, try writing:
```bash
echo 128 > /sys/class/hwmon/hwmonX/pwm1   # 0=停, 255=满速
```
If the fan speed changes → use the sysfs approach. No permission → `modprobe it87` or `modprobe nct6775`.

### Step 2: Check the EC Register Space

Load the kernel module to expose the EC's 256-byte registers:
```bash
sudo modprobe ec_sys write_support=1
sudo hexdump -C /sys/kernel/debug/ec/ec0/io
```

Use the **differential method** to locate the fan/temperature registers:
```bash
# 1. 存空闲状态
sudo xxd /sys/kernel/debug/ec/ec0/io > /tmp/ec_idle
# 2. 制造负载升温
stress -c 4 -t 60 &
sleep 30
# 3. 存负载状态
sudo xxd /sys/kernel/debug/ec/ec0/io > /tmp/ec_load
# 4. 对比
diff /tmp/ec_idle /tmp/ec_load
```

Interpreting the diff results:
- Values that increase → possibly temperature registers
- Values that change in sync with the fan noise → duty cycle or RPM registers
- Usually within the `0xC0-0xDF` range (rule of thumb)

Verify by writing:
```bash
echo -n -e '\x80' | sudo dd of=/sys/kernel/debug/ec/ec0/io bs=1 seek=0xCE 2>/dev/null
```

If the write succeeds and the fan speed changes → you have found a controllable register.

### Step 3: Check I/O Port Communication

On x86, the EC standardly occupies two I/O ports:
```c
#define EC_SC   0x66   // 状态/命令端口
#define EC_DATA 0x62   // 数据端口
```

Standard EC read/write protocol:
```c
// 读
while (inb(EC_SC) & 2);
outb(0x80, EC_SC);
while (inb(EC_SC) & 2);
outb(register_addr, EC_DATA);
while ((inb(EC_SC) & 1) == 0);
value = inb(EC_DATA);

// 写
while (inb(EC_SC) & 2);
outb(0x81, EC_SC);
while (inb(EC_SC) & 2);
outb(register_addr, EC_DATA);
while (inb(EC_SC) & 2);
outb(value, EC_DATA);
```

Different EC firmware may use private command sets; the standard `0x80`/`0x81` commands do not always work.

### Interface Decision Tree

```
sysfs 可用?  ──→  用 sysfs
否
ec_sys 可写? ──→  用 ec_sys 直写寄存器
否
I/O 端口通?  ──→  用 I/O 命令控制
否
└── 此机 EC 不开放手动控制
```

### Control Loop

```
while true:
    temp = 读最热设备温度       # sensors -u | grep _input 取最高
    duty = 指数曲线(temp)       # 见下方公式
    for each 已发现的风扇:
        写入风扇(duty)          # 遍历所有风扇
    sleep 5                     # 持续轮询防 EC 复位
```

### Exponential Curve Formula

```
duty = BASE + (100-BASE) × ((temp - START) / (MAX - START))²

BASE=40（最低转速），START=60（起调温度），MAX=75（满速温度）
```

Tuning cheat sheet:

| Goal | Adjustment |
|------|------|
| Cooler | Lower START/MAX, or raise the exponent to POWER=3 |
| Quieter | Raise START/MAX, or lower BASE to 30 |
| More responsive | Lower START by 5°C |
| Less responsive | Raise MAX by 5°C |

## Dependent Skills

- `linux-systemd` (optional): after an administrator manually installs and enables `blaze-fan.service` for boot-time autostart, use `linux-systemd` for read-only status inspection and controlled start/stop/restart/reload (`linux-systemd` intentionally excludes unit installation and `enable` persistence changes)

## Bundled Tools

- `blaze-fan.sh`: exponential-curve fan control daemon script
- `blaze-fan.service`: systemd autostart service unit

## Notes

1. **Do not assume there is only one fan**. Most laptops have 2 fans; use the differential method to locate each one.
2. **One write ≠ done**. The EC takes back control; you must keep polling (rewrite every 5 seconds).
3. **Do not run multiple fan tools at the same time** (nbfc, thinkfan, clevo-indicator); they conflict over EC control.
4. **`temp*_max` is not the current temperature** — that is the alarm threshold. Read `temp*_input`.
5. **There is no standard EC register layout**. 0xC6 may be temperature on one machine and RPM on another. Always confirm with the differential method.
