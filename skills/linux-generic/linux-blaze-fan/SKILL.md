# 炽风 — 通用 EC 风扇调速

## 技能描述

通用 EC（Embedded Controller）风扇调速方法论。不依赖品牌，只排查 EC 暴露了什么接口：sysfs → EC 寄存器 → I/O 端口，逐级降级，通哪个用哪个。附带指数曲线调速循环脚本 `blaze-fan.sh` 和 systemd 自启服务 `blaze-fan.service`。

## 使用场景

- 用户抱怨电脑发热、风扇噪音大
- 系统默认风扇策略过于保守或激进
- EC 封闭机器（多数笔记本）的手动调速
- 确认 EC 风扇接口是否可编程控制

## 执行流程

### 排查接口（三步法）

```
① sysfs       ── 最安全，内核封装好
② EC寄存器     ── 次之，直接读写 EC 内存空间
③ I/O端口命令  ── 最底层，裸硬件协议
```

### Step 1: 查 sysfs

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

有输出则试写：
```bash
echo 128 > /sys/class/hwmon/hwmonX/pwm1   # 0=停, 255=满速
```
风扇变速 → sysfs 方案。无权限 → `modprobe it87` 或 `modprobe nct6775`。

### Step 2: 查 EC 寄存器空间

加载内核模块暴露 EC 256 字节寄存器：
```bash
sudo modprobe ec_sys write_support=1
sudo hexdump -C /sys/kernel/debug/ec/ec0/io
```

**必须持久化——否则重启后守护空转**（真实事故：重启后 ec_sys 未加载，dd 打不开 io 文件，守护进程静默空转，风扇由 BIOS 兜底）：
```bash
# 1. 写支持参数
echo 'options ec_sys write_support=1' | sudo tee /etc/modprobe.d/ec_sys.conf
# 2. 开机自动加载
echo 'ec_sys' | sudo tee /etc/modules-load.d/ec_sys.conf
# 3. 立即加载并验证
sudo modprobe ec_sys write_support=1
cat /sys/module/ec_sys/parameters/write_support   # 必须输出 Y
```

用**差分法**定位风扇/温度寄存器：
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

差分结果解读：
- 数值升高的 → 可能是温度寄存器
- 数值变化且与风扇声关联 → 占空比或 RPM 寄存器
- 一般在 `0xC0-0xDF` 范围内（经验值）

验证写入：
```bash
echo -n -e '\x80' | sudo dd of=/sys/kernel/debug/ec/ec0/io bs=1 seek=0xCE 2>/dev/null
```

写入成功且风扇变速 → 找到了可控寄存器。

### Step 3: 查 I/O 端口通信

EC 在 x86 上标准占用两个 I/O 端口：
```c
#define EC_SC   0x66   // 状态/命令端口
#define EC_DATA 0x62   // 数据端口
```

标准 EC 读写协议：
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

不同 EC 固件可能使用私有命令集，标准 `0x80`/`0x81` 不一定有效。

### 接口取舍决策树

```
sysfs 可用?  ──→  用 sysfs
否
ec_sys 可写? ──→  用 ec_sys 直写寄存器
否
I/O 端口通?  ──→  用 I/O 命令控制
否
└── 此机 EC 不开放手动控制
```

### 控制循环

```
while true:
    temp = 读最热设备温度       # sensors -u | grep _input 取最高
    duty = 指数曲线(temp)       # 见下方公式
    for each 已发现的风扇:
        写入风扇(duty)          # 遍历所有风扇
    sleep 5                     # 持续轮询防 EC 复位
```

### 指数曲线公式

```
duty = BASE + (100-BASE) × ((temp - START) / (MAX - START))²

BASE=40（最低转速），START=60（起调温度），MAX=75（满速温度）
```

调参口诀：

| 想要 | 调法 |
|------|------|
| 更凉快 | 降 START/MAX，或提指数 POWER=3 |
| 更安静 | 升 START/MAX，或降 BASE=30 |
| 更敏感 | START 降 5°C |
| 更迟钝 | MAX 升 5°C |

## 依赖技能

- `linux-systemd`（可选联动）：管理员在终端手动安装并启用 `blaze-fan.service` 实现开机自启后，可调用 `linux-systemd` 进行只读状态巡检及受控启停/重启/重载（`linux-systemd` 不执行单元文件安装与 `enable` 持久化变更）

## 附带工具

- `blaze-fan.sh`：指数曲线调速守护脚本（三后端：EC 直写 ec_sys > Clevo > nbfc，EC 直写参数可用环境变量 `FAN_EC_*` 按机型覆盖）
- `blaze-fan.service`：systemd 自启服务单元

## 注意事项

1. **不要假设只有一个风扇**。多数笔记本有 2 个风扇，用差分法逐个定位。
2. **写完一次 ≠ 成功**。EC 会抢回控制权，必须持续轮询（每 5 秒重写）。
3. **不要同时跑多个风扇工具**（nbfc、thinkfan、clevo-indicator），抢 EC 控制权冲突。
4. **`temp*_max` 不是当前温度**，那是报警阈值。读 `temp*_input`。
5. **EC 寄存器布局没有标准**。0xC6 在 A 机器是温度，在 B 机器可能是 RPM。必须差分确认。
6. **守护日志刷"断开的管道"** 不是接口问题——是 dd 打不开 io 文件（ec_sys 未加载或只读）。查 `cat /sys/module/ec_sys/parameters/write_support` 是否 Y，`lsmod | grep ec_sys` 是否加载。
7. **服务"在运行"但风扇不听** 多为重启后 ec_sys 丢失的隐形故障——服务每 5 秒空转不报致命错。部署后必须重启机器验证，或至少确认 modules-load.d 已配。
8. **dd 写 EC 报"设备上没有空间"** 因 io 文件固定 256 字节硬边界。`bs=1 seek=N` 单字节写安全；多字节写越 0xFF 即 ENOSPC。
