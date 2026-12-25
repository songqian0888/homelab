## 背景

家里有两台京东云无线宝鲁班 AX1800（型号 `RE-CP-02`，MT7621，16MB SPI NOR），按 MAC 尾段命名为 **C52D** 和 **6A68**。目标是把两台都刷成 OpenWrt，摆脱原厂 JDCOS 的限制。

| 设备 | MAC | 原厂固件 | 结果 |
|---|---|---|---|
| **C52D** | `…:C5:2D`（64G eMMC 版） | JDCOS r4310 | ✅ OpenWrt 25.12.5 + 55.6G extroot + OpenClash，运行中 |
| **6A68** | `DC:D8:7C:29:6A:68`（128MB 无 eMMC 版） | JDCOS 4.3.1.r4308 | ⏸ U-Boot 已换（可逆），OpenWrt 未刷，原厂系统正常运行 |

---

## 一、通用刷机流程（免拆机、免 TTL）

### 1. 开启 Telnet

登录原厂后台（`192.168.68.1`）后，通过 F12 Console 调用 `/jdcapi` 的 `set_port_forward` 命令注入执行 `factory_hm info telnet 1` 与 `telnetd`，随后用 Telnet（23 端口，`root`）登录。

### 2. 只读检查（闸门）

```sh
cat /proc/mtd      # mtd0 Bootloader / mtd2 Factory 绝不能被误写
lsblk               # 确认是否有 mmcblk0（决定能否 extroot）
df -h
```

### 3. 全量备份（最关键）

- 备份 `mtd0~mtd6` 共 7 个分区，全部传回本地并做 SHA256 校验。
- 6A68 备份在 `backup/6A68/`（约 33MB），C52D 备份在 `backup/C52D/`（约 1.3GB，含 eMMC 镜像）。
- **`mtd0_Bootloader.bin` 是回原厂的唯一凭据，绝不能丢。**
- 传输方式：JDCOS 的 dropbear 太老（只支持 SHA-1），scp 连不上；`nc` 无监听模式；最终用自写 HTTP 传输服务（`scripts/xfer.py`）+ `curl` 完成，速度约 10MB/s。

### 4. 写入第三方 U-Boot

- 文件：`u-boot-mt7621-68.bin`（来自 [DragonBluep/uboot-mt7621](https://github.com/DragonBluep/uboot-mt7621)），229146 字节，SHA256 `805e6fca…4a203b`。
- 只写 `/dev/mtd0`；写 mtd2 会丢无线校准直接变砖。
- 写后读回校验：`sha256sum /dev/mtd0` 会读到 262144 字节（尾部含 `0xFF` 填充）导致哈希对不上；必须 `head -c 229146` 后再 `cmp`。

### 5. Recovery 刷固件

- 断电 → 按住 **reset 针孔** → 插电 → **状态灯闪 5 下（约 1 秒）立刻松手** → 浏览器打开 `http://192.168.68.1/`，页面标题为 `MediaTek U-Boot System Recovery Mode`。
- 只上传 `openwrt-25.12.5-ramips-mt7621-jdcloud_re-cp-02-squashfs-sysupgrade.bin`（8127021 字节，SHA256 `8fd7653a…f02dc0`），**不要传 `initramfs-kernel.bin`**。
- 看到 `Upgrade successfully!` 后继续等约 5 分钟再断电；正常上电等待 3–5 分钟。

### 6. 首次进入 OpenWrt

电脑以太网设为 `192.168.1.2/24`，访问 `http://192.168.1.1`，`root` + 空密码登录并立即设密码，安装中文语言包。

### 7. 可选：extroot 扩容（仅 C52D）

把 `mmcblk0p4`（约 54.4G）格式化为 ext4 作为 `/overlay`，可用空间从约 7MB 提升到 55.6G，之后才装得下 OpenClash 及其 mihomo 内核。

---

## 二、C52D 最终状态

- 系统：**OpenWrt 25.12.5**（Linux 6.12.94），vantage 主题 + 中文包
- 存储：eMMC `mmcblk0p4` → ext4 `/overlay`，约 **55.6G** 可用；启用了 swap
- 代理：**OpenClash 0.48.002 + mihomo 内核**，14 个节点，透明代理正常
- 网络：WAN 由光猫 DHCP 下发 `192.168.18.70`；LAN `192.168.1.1/24`；WiFi `LuBan`
- 硬件加速已开启；WAN 侧 DNS 显式指定公共 DNS（光猫下发 DNS 拒答）

---

## 三、6A68 最终状态与卡点

### 核心差异：这台没有 eMMC

- `cat /proc/partitions` 没有 `mmcblk0`，`/dev/mmcblk*` 不存在；
- `mtk-sd` 驱动已绑定 `1e130000.sdhci`，但 `/sys/class/mmc_host/mmc0/` 下无卡设备节点 → **物理上没有 eMMC 颗粒**（128MB 版）；
- 也没有 USB，无法外接存储。

因此无法 extroot：OpenWrt 刷完后 `rootfs_data` 仅约 7.2MB，而 `mihomo-mipsle-softfloat` 解压后 63.5MB，**OpenClash 在这台机器上无解**。

### Recovery 失败原因

第一次按教程「按住 5–10 秒」松手，结果仍正常启动进入 JDCOS 登录页。查阅 U-Boot README 后确认按键时序是：

| 松手时机 | 指示灯 | 模式 |
|---|---|---|
| 灯闪 5 下（约 1s）松手 | 闪 5 下后停 | ✅ Web Recovery |
| 按到灯停止闪烁（约 6s） | 闪 6 秒 | TFTP 下载模式 |
| 超过 6 秒 | — | 正常启动 |

教程写的「5–10 秒」是错的，会落入 TFTP 或直接跳过。另外 reset 针孔与 Joy 键的 GPIO 不同，需用 reset 孔尝试（判断标准：插电后指示灯必须开始闪）。

### 当前状态

| 项目 | 状态 |
|---|---|
| 原厂 JDCOS 4.3.1.r4308 | ✅ 正常运行（`192.168.68.1`） |
| mtd0 Bootloader | ⚠️ 已替换为第三方 U-Boot，已验证可正常引导原厂系统 |
| mtd1~mtd6 | ✅ 原厂未改动 |
| OpenWrt | ❌ 未刷入 |
| 备份 | ✅ 7 分区备份 + 写入后 mtd0 快照，SHA256 全部校验通过 |
| 风险 | 低；U-Boot 可逆（写回 `mtd0_Bootloader.bin` 即可） |

---

## 四、踩坑清单

| # | 坑 | 对策 |
|---|---|---|
| 1 | 6A68 无法 extroot / 装 OpenClash | 确认无 eMMC（128MB 版），归档暂停 |
| 2 | Recovery 进不去，总进京东登录页 | 灯闪 5 下即松手；用 reset 孔；灯不闪说明按键 GPIO 不匹配 |
| 3 | `sha256sum /dev/mtd0` 校验失败 | 读取长度 262144 含 `0xFF` 填充，须 `head -c 229146` 后比对 |
| 4 | 传了 `initramfs-kernel.bin` | 启动后仍回 Recovery；只传 `squashfs-sysupgrade.bin` |
| 5 | 写完 U-Boot 立即断电 | 先 `cmp` 读回校验再重启 |
| 6 | 写错 mtd2 | 只写 `/dev/mtd0`；mtd2 是无线校准 |
| 7 | `Upgrade successfully!` 后立刻断电 | 继续等 5 分钟 |
| 8 | scp/nc 传备份失败 | 改用 HTTP 双向传输 + curl |
| 9 | 代理软件 TUN 劫持 192.168.68.x | 刷机全程关闭 FlClash 等 |
| 10 | 光猫下发 DNS 拒答 | WAN 侧设置 `peerdns=0` + 公共 DNS |

---

## 五、回滚到原厂（6A68）

```sh
mtd write mtd0_Bootloader.bin /dev/mtd0   # 必须用原厂备份，不要用 mtd0_now.bin
mtd write mtd3_firmware.bin /dev/mtd3
mtd write mtd6_rootfs_data.bin /dev/mtd6  # 可选：恢复原厂配置
sync && reboot
```

---

## 六、后续计划

- [ ] 6A68：用 reset 针孔按「灯闪 5 下松手」进 Recovery，刷入 OpenWrt 25.12.5；接受无 OpenClash（仅装中文包 / vantage 主题，或轻量 ss-redir + ipset 方案）
- [ ] 或者给 6A68 刷回原厂并作为备用 AP / Mesh 节点
- [ ] 将刷机脚本与脱敏后的文档整理进本仓库

---

## 七、说明

- 本文已脱敏，不包含任何明文密码、WiFi 密钥或私钥。
- 完整本地记录：`re-cp-02-flash-kit/RE-CP-02-刷机改造项目总结.md`、`OpenWrt-使用手册.md`、`6A68-刷机记录.md`。

---

## 八、2026-12-17 更新：C52D 现状补充

### 软件现状（OpenWrt 25.12.5）

- 系统：OpenWrt 25.12.5（`r33051-f5dae5ece4`，Linux 6.12.94），vantage 主题（8 个包）+ 中文包，apk 源为清华镜像
- 存储：eMMC `mmcblk0p4` → ext4 `/overlay`，可用约 55.6G，已启用 swap
- 代理：OpenClash 0.48.002 + mihomo（mipsle-softfloat）内核，14 节点透明代理运行中
- 已装软件：`dnsmasq-full`、`bash`、`htop`、`curl`、`nano`、`unzip`、`openssh-sftp-server`、`coreutils`、`ip-full` 等
- 网络：WAN `192.168.18.70`（光猫 DHCP），LAN `192.168.1.1/24`，WiFi `LuBan`

### 新增 WAN 侧管理规则

参照硬酷 R1 的做法，在 C52D 上新增一条防火墙规则，仅放行家庭主网段访问 C52D 的 22/80 端口，主 WiFi 下即可直接管理：

```sh
uci add firewall rule
uci set firewall.@rule[-1].name='Allow-HomeLAN-Admin'
uci set firewall.@rule[-1].src='wan'
uci set firewall.@rule[-1].src_ip='192.168.18.0/24'
uci set firewall.@rule[-1].proto='tcp'
uci set firewall.@rule[-1].dest_port='22 80'
uci set firewall.@rule[-1].target='ACCEPT'
uci commit firewall
/etc/init.d/firewall reload
```

实测（笔记本连主 WiFi）：

| 管理对象 | 入口 | 结果 |
|---|---|---|
| C52D LuCI | `http://192.168.18.70` | ✅ 可访问 |
| C52D SSH | `ssh root@192.168.18.70` | ✅ 可登录 |

> 补充：C52D 与 R1 的软件对比已完成——R1 官方源可装的 `bash`、`htop`、`curl`、`nano`、`unzip`、`openssh-sftp-server`、`coreutils`、`ip-full`、`dnsmasq-full` 及 OpenClash 所需 tproxy 系列依赖均已具备；R1 已安装其中第一组工具与 OpenClash 0.48.002（仅安装未配置未启用，详见 #2）。
