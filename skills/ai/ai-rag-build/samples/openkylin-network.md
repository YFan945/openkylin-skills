# openKylin 网络配置

## 有线网络配置
openKylin 使用 UKUI 桌面环境。配置有线网络，打开「设置 → 网络」，选择有线连接，
可设置 IP 地址为自动获取(DHCP)或手动指定。手动配置需要填写 IP、子网掩码、网关和 DNS。

## 无线网络连接
点击桌面右下角的网络图标，选择可用的 Wi-Fi 网络，输入密码即可连接。
支持 WPA2/WPA3 加密方式。

## 命令行配置
也可以使用命令行配置网络。查看接口：`ip addr`。配置临时 IP：
`sudo ip addr add 192.168.10.100/24 dev eth0`。
使用 nmcli 管理连接：`nmcli connection show`。
