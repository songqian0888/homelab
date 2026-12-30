# 家庭 Homelab 折腾记录

> 从两台京东云鲁班刷 OpenWrt，到硬酷 R1 上 PVE + OpenWrt 的 All-in-One 软路由，再到全屋 WiFi 信道优化、WiFi 侧管理通道与国内环境工具集。
>
> 更新日期：2026-12-30 · 所有密码、密钥、Tailscale IP、公网出口 IP 均已脱敏

![家庭网络拓扑](assets/home-net.png)

> 交互式版本（可缩放、查看节点说明）：[`assets/home-net.html`](assets/home-net.html)

---

## 0. 仓库说明（2026-12-30）

本仓库是家庭 Homelab 的**公开记录与同步中心**：本地电脑、GitHub、AI Agent 服务器（VM 102 `~/homelab`）各一份，用 `git pull` 同步。所有文件均已脱敏——不含密码、API Key、magpie Web Key、配对 token、Tailscale IP 与公网出口 IP（统一写作 `<TAILSCALE_IP>`、`<PROXY_EXIT_IP>` 等占位符）。

| 目录 / 文件 | 内容 |
|---|---|
| `README.md` | 本文：家庭 Homelab 总记录（架构、设备、配置、踩坑、待办） |
| `index.html` + `assets/` | 静态展示页（部署到 R1 OpenWrt `/www/homelab/`，访问 `http://192.168.18.165/homelab/`） |
| `docs/PVE-AI-Agent-实施方案.md` | AI Agent VM 102 的方案与部署记录 |
| `issues/` | 各阶段折腾记录（Issue 即博客），编号与 GitHub Issue 一一对应 |
| `scripts/` | 运维 / 部署脚本（凭据一律走环境变量） |
| `.github/ISSUE_TEMPLATE/` | 新 Issue 模板 |

**Issue 索引**

| Issue | 记录 |
|---|---|
| #1 | 两台京东云鲁班 RE-CP-02 刷 OpenWrt（[草稿](issues/0001-luban-openwrt.md)） |
| #2 | 硬酷 R1 折腾 All-in-One：PVE 9.3.1 + OpenWrt（[草稿](issues/0002-r1-aio.md)） |
| #3 | 家庭 Homelab 现状与网络架构（置顶，[草稿](issues/0003-homelab-overview.md)） |
| #4 | 硬酷 R1 AI Agent 实践：VM 102 + magpie + Codex/Pi + Alma（[草稿](issues/0004-ai-agent.md)） |
| #5 | 小米电视 EA75 2022款去广告与桌面守护：ADB 禁用广告包 + Aerial + 存储清理（[草稿](issues/0005-xiaomi-tv-ea75.md)） |

> 约定：`backups/`、`Homelab-bookmarks.html`、密钥与订阅文件不入库（见 `.gitignore`）；新增文档前先检查敏感值，用占位符替代。

---

## 1. 成果一览

| 项目 | 状态 |
|---|---|
| 京东云鲁班 **C52D** 刷 OpenWrt | ✅ OpenWrt 25.12.5 + 55.6G extroot overlay + OpenClash，运行中；已加 WAN 侧管理规则 |
| 京东云鲁班 **6A68** 刷 OpenWrt | ⏸ 暂停归档（无 eMMC，U-Boot 已换且可逆，原厂 JDCOS 正常运行） |
| 硬酷 **R1** 安装 PVE 9.3.1 | ✅ 内核 7.0.14-34-pve，49 个包升级，中科大镜像源，去订阅弹窗 |
| R1 上运行 **OpenWrt VM 101** | ✅ 官方 OpenWrt 25.12.6（内核 6.12.112），flow offloading，2C/2G/1G |
| R1 旧 **OpenWrt VM 100** | ⏸ 22.03.9 原厂镜像，已关机、`onboot=0`，保留作回滚 |
| R1 主题与国内工具集 | ✅ MaoFan 猫点饭主题 + 中文界面 + 阿里/腾讯 DoH + ttyd/UPnP/nlbwmon/watchcat/WOL/BBR 等 |
| R1 **OpenClash 0.48.002** | ✅ 已灰度启用：复制 C52D 订阅，`redir-host`，**仅代理 VM 102（`192.168.1.10`）**，主网段与 R1 管理入口不受影响 |
| R1 **AI Agent VM 102** | ✅ Ubuntu 24.04.5 LTS，4C/8G/150G；Codex 0.180.0、pi 1.11.0、herdr-core 0.1.23、magpie 0.1.7603、Alma Server 0.4.3052、Tailscale 1.106.6（已登录） |
| 全屋无线信道优化 | ✅ 2.4G 三信道错开 1 / 6 / 11，5G 改用 149 信道 |
| WiFi 侧管理通道 | ✅ 不插网线也能管理 PVE、OpenWrt 与 C52D（见第 4 节） |
| 小米电视 **EA75 2022款** 去广告 | ✅ ADB 禁用 5 个广告/统计包 + Aerial 桌面守护 + 清原厂桌面残留 767MB（剩余 1.0GB），待机守桌面测试中（见 Issue #5） |

---

## 2. 设备清单

| 设备 | 硬件 / 型号 | 角色 | 地址 | 状态 |
|---|---|---|---|---|
| 光猫 **CU_j4Fx** | 联通光猫 | 唯一路由器 + DHCP + WiFi | `192.168.18.1` | 运行中，超管密码未知 |
| **CU-7E8C** | 中兴 ZXHN E2638 | 桥接 AP（网线回程） | `192.168.18.127` | 2.4G 信道 6 / 5G 149 |
| **CU-C736** | 中兴 ZXHN E2638 | 桥接 AP（网线回程） | `192.168.18.126` | 2.4G 信道 11 / 5G 36 |
| **C52D** | 京东云鲁班 RE-CP-02（MT7621） | 二级 NAT · OpenWrt 25.12.5 | WAN `192.168.18.70` · LAN `192.168.1.1` | 运行中，SSID `LuBan` |
| **6A68** | 京东云鲁班 RE-CP-02（128MB，无 eMMC） | 备用 / 归档 | 原厂 `192.168.68.1`（隔离调试时） | 原厂 JDCOS 4.3.1.r4308，U-Boot 已换 |
| **硬酷 R1** | iKOOLCORE R1 · N6005 4C · 16G · 477G NVMe · 4×2.5G (igc) | PVE 宿主机 + OpenWrt VM + AI Agent VM | WAN `192.168.18.165` · PVE `192.168.1.2` · OpenWrt `192.168.1.1` · VM 102 `192.168.1.10` | 运行中 |
| **我的电脑** | 笔记本 | 管理终端 | WiFi `192.168.18.68` · 有线 `192.168.1.100/24` | — |
| **米家极客版** | — | IoT | `192.168.18.47` | 接入 AP 未确认 |
| **小米电视 EA75** | 2022款 · MiTV-ASTP0 · Android 9 · 1.5G+8G | WiFi 终端（CU-7E8C）· Aerial 桌面 | `192.168.18.13` | 运行中；已去广告，存储剩余 1.0GB（见 Issue #5） |

> 两台鲁班按 MAC 尾段命名为 **C52D** 与 **6A68**，方便区分。
>
> R1 的 WAN 地址由光猫 DHCP 分配，迁移官方 OpenWrt 后变为 `192.168.18.165`（原 `192.168.18.164` 已弃用）。

---

## 3. 网络架构

### 3.1 主网段 `192.168.18.0/24`

- 光猫 `192.168.18.1` 是唯一路由器与 DHCP 服务器。
- 两台 ZTE E2638 均为 **AP 桥接模式**，通过网线回程到光猫，无无线中继损耗；全屋二层互通。
- 光猫 DHCP 下发的 DNS 为它自己（`192.168.18.1`），但实测该 DNS **拒绝查询**；因此各需要上网的设备均显式指定了公共 DNS（如 `223.5.5.5` / `223.6.6.6`）。

### 3.2 C52D：独立二级 NAT

- WAN 由光猫 DHCP 下发 `192.168.18.70`，LAN 自建 `192.168.1.0/24`，与主网段隔离。
- 系统 OpenWrt 25.12.5（Linux 6.12.94），vantage 主题 + 中文包；apk 源为清华镜像。
- 55.6G eMMC 分区格式化为 ext4 作为 `/overlay`，装 OpenClash 等插件无空间压力；已启用 swap。
- 已装软件：OpenClash 0.48.002 + mihomo（mipsle-softfloat）透明代理、`dnsmasq-full`、`bash`、`htop`、`curl`、`nano`、`unzip`、`openssh-sftp-server`、`coreutils`、`ip-full` 等。
- 开启 WiFi `LuBan`。
- 已加 **WAN 侧管理规则** `Allow-HomeLAN-Admin`（wan 源 `192.168.18.0/24` → tcp 22/80 ACCEPT），在主 WiFi 下可直接 `http://192.168.18.70` 与 `ssh root@192.168.18.70`。

### 3.3 硬酷 R1：PVE + OpenWrt All-in-One

#### 物理网口映射

| 物理口 | PVE 网卡 | 归属网桥 | 用途 |
|---|---|---|---|
| LAN1 | `nic0` | `vmbr0` | LAN（PVE 管理口，插网线调试用） |
| LAN2 | `nic1` | `vmbr0` | LAN（可接终端） |
| LAN3 | `nic2` | `vmbr0` | LAN（可接终端） |
| **LAN4** | `nic3` | **`vmbr1`** | **WAN（接光猫 LAN 口）** |

`/etc/network/interfaces` 关键片段：

```ini
iface nic0 inet manual
iface nic1 inet manual
iface nic2 inet manual
iface nic3 inet manual

auto vmbr0
iface vmbr0 inet static
    address 192.168.1.2/24
    gateway 192.168.1.1
    bridge-ports nic0 nic1 nic2
    bridge-stp off
    bridge-fd 0

auto vmbr1
iface vmbr1 inet manual
    bridge-ports nic3
    bridge-stp off
    bridge-fd 0
```

> PVE 宿主机与 OpenWrt LAN 同在 `vmbr0`，因此 PVE 用 `192.168.1.2`、OpenWrt 用 `192.168.1.1`，网关指向 OpenWrt。

#### VM 101（OpenWrt 25.12.6，当前主用）

| 项目 | 配置 |
|---|---|
| VMID / 名称 | `101` / `OpenWrt-25` |
| 镜像 | 官方 `openwrt-25.12.6-x86-64-generic-ext4-combined-efi.img.gz`（内核 6.12.112，SHA256 `1ef06b32…2f739`），离线扩容分区到 1G |
| 系统 | OpenWrt 25.12.6（`r33311-981c978eff`），firewall4 / nftables，`apk` 包管理器 |
| 机型 | q35 + OVMF |
| CPU / 内存 | 2 vCPU / 2048 MB |
| 磁盘 | `local-lvm`，1G，virtio-scsi |
| 网卡 | `net0` → `vmbr0`（LAN）<br>`net1` → `vmbr1`（WAN） |
| 其他 | `onboot=1`，`serial0: socket` |

#### VM 100（原厂 OpenWrt 22.03.9，保留回滚）

- 镜像 iKOOLCORE R1 官方 `openwrt-x64-R22.3.9-iKOOLCORE-R1-squashfs-combined-efi.img.gz`（SHA256 `7c45fa44…c8cc17`），内核 6.1.20。
- q35 + OVMF，2 vCPU / 2048 MB，`local-lvm` 420M（virtio-scsi-single，iothread/discard），双 virtio 网卡 queues=2。
- 原厂镜像预装 21 个服务（AdGuardHome、OpenClash、Samba 等）已全部停用，内存占用约 80MB。
- 迁移后已关机并设 `onboot=0`，磁盘保留；如新版异常可 `qm start 100` 回滚（回滚时需临时改回光猫接线/地址）。
- 未迁移原因：22.03.9 较老（opkg + fw3 体系），且无 FullCone 以外的明显优势；官方 25.12.6 更新、更干净，代价是没有 FullCone。

#### VM 102（ai-agent，AI Agent 运行环境）

| 项目 | 配置 |
|---|---|
| VMID / 名称 | `102` / `ai-agent` |
| 镜像 | Ubuntu 24.04 LTS cloud image（`noble-server-cloudimg-amd64.img`，SHA256 `8b30889c…f8757`，清华镜像下载） |
| 系统 | Ubuntu 24.04.5 LTS（内核 6.8.0-155-generic），时区 Asia/Shanghai，apt 源中科大 |
| 机型 | q35 + OVMF（4M，未预置密钥） |
| CPU / 内存 | 4 vCPU（host）/ 8192 MB（balloon=0） |
| 磁盘 | `local-lvm`，150G，virtio-scsi-single（discard/iothread/ssd），实际占用约 5G |
| 网卡 | `net0` virtio → `vmbr0`（MAC `BC:24:11:54:91:D2`），静态 `192.168.1.10/24`，网关/DNS `192.168.1.1` |
| 其他 | `onboot=1`，Guest Agent，cloud-init（`ciuser=ops`，SSH 公钥 `keys/ai-vm-key`），快照 `base-20261217` / `upgraded-20261223` / `upgraded-20261225` |

- 用户：`ops`（uid 1000，NOPASSWD sudo，SSH 密钥 + 内网密码登录）；`agent`（uid 1001，无 sudo，`linger=yes`，运行全部 AI 服务）。
- 安全：sshd 禁 root，仅允许 `ops`（密码或 ed25519 公钥）；ufw 默认拒绝入站，放行 `192.168.1.0/24` 与 `tailscale0` 的 22/tcp，以及 `192.168.18.0/24`/`192.168.1.0/24` 的 3430/tcp；3425/23001 仅 `127.0.0.1`，3430 监听 `0.0.0.0`，无公网映射。
- 软件栈：Node.js v24.24.0、uv 0.13.17、Codex CLI 0.180.0、pi 1.11.0、herdr-core 0.1.23、magpie 0.1.7603、Alma Server 0.4.3052、Tailscale 1.106.6。
- magpie 更新策略：渠道 `stable`（每周一版，紧急版本除外），自动检查/下载间隔 24h；本地备份 `homelab/backups/magpie-backup-20261225.bak`（含供应商密钥，口令另存 `.pass.txt`，需移入密码管理器）。
- 常驻服务（`systemd --user`，agent）：`herdr-core.service`（socket `/run/user/1001/herdr-core/default.sock`）、`magpie.service`（网关 `127.0.0.1:3425`，Web `0.0.0.0:3430`）、`alma-server.service`（`127.0.0.1:23001`，`ALMA_TOOL_APPROVAL=ask`）；`tailscaled`（systemd，enabled/active，Tailscale IP 已脱敏）。
- herdr 工作区 `work`（`~/work`）有 Pi 会话；Codex 已绑定 `copilot/gpt-4.1`，按需启动。magpie 已接入 Copilot（songqian0888），Codex/Pi/Alma 均指向 `copilot/gpt-4.1`；Alma 手机已通过 Relay 配对。
- 出网：经 R1 OpenClash 白名单代理（实测出口已脱敏），`api.openai.com` 可达。
- 详细方案与部署记录见仓库根目录 `PVE-AI-Agent-实施方案.md`。

#### OpenWrt 侧配置（VM 101）

| 项目 | 值 |
|---|---|
| LAN | `192.168.1.1/24`（`br-lan`），DHCP 池 `192.168.1.150–249`（避开 `.100` 静态调试地址） |
| WAN | `eth1`，DHCP，获得 `192.168.18.165/24`，网关 `192.168.18.1` |
| WAN DNS | `223.5.5.5`、`223.6.6.6`（`peerdns=0`，绕开光猫拒答的 DNS） |
| 转发 | 软件 **flow offloading**（flowtable `ft`），nftables 规则集 |
| NAT | 标准 MASQUERADE（**无 FullCone**，已接受） |
| 主机名 | `R1-OpenWrt` |
| 中文界面 | `luci-i18n-base-zh-cn`、`luci-i18n-firewall-zh-cn`，`luci.main.lang=zh_cn` |
| 主题 | MaoFan 猫点饭 1.3.0（`huladabang/luci-theme-maofan`，`luci.main.mediaurlbase=/luci-static/maofan`） |
| apk 源 | `mirrors.ustc.edu.cn/openwrt` |
| 存储 | 根分区 990.5M，已用约 135M（14%） |
| 管理 | LuCI `http://192.168.1.1`，SSH `root@192.168.1.1` |

**已装国内环境工具：**

| 组件 | 配置 / 说明 |
|---|---|
| `https-dns-proxy` | 阿里 DoH `dns.alidns.com`（`127.0.0.1#5053`）+ 腾讯 DoH `doh.pub`（`127.0.0.1#5054`），dnsmasq `noresolv` 指向上游；`force_ip_family=ipv4`，`force_dns` 仅 lan |
| `luci-app-ttyd` | 监听 `0.0.0.0:7681`，防火墙已放行 |
| `luci-app-upnp` + `miniupnpd-nftables` | 已启用；WAN 是 `192.168.18.165` 私网（双 NAT），日志提示端口转发不可用，属预期 |
| `luci-app-nlbwmon` + `nlbwmon` | 流量统计 |
| `luci-app-watchcat` | ping `223.5.5.5` 监测断网并重启网络 |
| `luci-app-wol` + `etherwake` | 网络唤醒 |
| `kmod-tcp-bbr` | 默认拥塞控制已为 `bbr`；队列保持 `fq_codel`（无 `sch_fq` 模块） |
| NTP | `ntp.aliyun.com` / `ntp.tencent.com` / `cn.pool.ntp.org` |
| 基础工具 | `bash`、`htop`、`curl`、`nano`、`unzip`、`openssh-sftp-server`、`coreutils`、`coreutils-nohup`、`ip-full`、`terminfo`、`ca-certificates` |
| `luci-app-openclash` 0.48.002 | **已灰度启用**：订阅复制自 C52D（`/etc/openclash/config/sub.yaml`，瞬云-TikTok直播专线），`en_mode=redir-host`，`lan_ac_mode=1` + 白名单 `192.168.1.10`（仅 VM 102），`router_self_proxy=0`，UDP 代理开、QUIC 禁，`update=0`；内核 mihomo v1.19.34 位于 `/etc/openclash/core/clash_meta` |

> 关于 OpenClash：包安装时会向 `/etc/config/firewall` 写入 `firewall.openclash` include（指向 `/var/etc/openclash.include`）。服务未启动时该文件不存在，`fw4 check` 只给一行提示（规则集仍通过），启动 OpenClash 后会自动生成，保留即可。
>
> 灰度启用要点：`lan_ac_white_ips` 必须用 `uci add_list` 写成列表，写成单值字符串会导致 nft 集合为空、白名单不生效；配置备份在 R1 `/root/openclash.config.bak.20261217`。异常时 `openclash stop` 即恢复直连（仅影响 VM 102 出网）。

#### PVE 优化

- 软件源切换为**中科大镜像**（Debian + Proxmox `pve-no-subscription`），原企业源备份在 `/root/apt-enterprise-backup/`。
- 去掉「No valid subscription」弹窗：补丁脚本见 [`scripts/patch_nag.py`](scripts/patch_nag.py)。
  - 注意：升级 `proxmox-widget-toolkit` 会覆盖补丁，升级后需要重跑一次并重启 `pveproxy`。
- 内核从 `7.0.14-30-pve` 升级到 **`7.0.14-34-pve`**（共 49 个包升级）。
- `/etc/sysctl.d/99-pve-tuning.conf`：

  ```ini
  vm.swappiness = 10
  vm.vfs_cache_pressure = 50
  ```

- `/etc/resolv.conf` 修正为 `nameserver 192.168.1.1`（原安装值为 `233.5.5.5`，属于笔误，无法解析域名）。

### 3.4 无线信道优化

| AP | 频段 | 优化前 | 优化后 |
|---|---|---|---|
| CU-7E8C | 2.4G | 自动（8） | **6** / 20MHz |
| CU-7E8C | 5G | 自动（44） | **149** / 80MHz |
| CU-C736 | 2.4G | 自动（9） | **11** / 20MHz |
| CU-C736 | 5G | 36 | 36（保持） |

- 三家 AP 的 2.4G 分别落在 1 / 6 / 11，互不重叠。
- 修改通过中兴后台 `logintoken_lua.lua` 取 token → `sha256(密码+token)` 登录 → `Localnet_WIFI_Advanced_RF_lua.lua` 提交，回读并重新扫描验证；20 台客户端随后重连。
- 观察：CU-7E8C 承载 19 台 IoT；CU-C736 基本空载，已连续运行 192 天。

---

## 4. 管理入口

不再需要每次插网线到 R1 的 LAN1：只要连着家里 WiFi（`192.168.18.0/24`）即可访问。R1 侧入口全部收敛到 WAN 地址 `192.168.18.165`：

| 管理对象 | 入口 | 说明 |
|---|---|---|
| OpenWrt LuCI | `http://192.168.18.165` | 防火墙规则放行 `192.168.18.0/24` 的 22/80/443/7681 |
| OpenWrt SSH | `ssh root@192.168.18.165` | dropbear `wan` 监听实例 |
| Web 终端 ttyd | `http://192.168.18.165:7681` | `luci-app-ttyd`，监听 0.0.0.0:7681 |
| PVE Web | `https://192.168.18.165:8006` | DNAT → `192.168.1.2:8006` |
| PVE SSH | `ssh -p 2222 root@192.168.18.165` | DNAT 2222 → `192.168.1.2:22` |
| C52D LuCI | `http://192.168.18.70` | 仅放行 `192.168.18.0/24` 的 22/80 |
| C52D SSH | `ssh root@192.168.18.70` | 同上 |
| AI Agent VM 102 SSH | `ssh -p 2223 ops@192.168.18.165` | 主 WiFi 直连（OpenWrt DNAT 2223→192.168.1.10:22，仅放行 `192.168.18.0/24`）；`ops` 支持密码+密钥，密钥方式仍可经 PVE 2222 跳板 |
| magpie Web | `http://192.168.18.165:3430/?k=<MAGPIE_WEB_KEY>` | 主 WiFi 直连（DNAT 3430→192.168.1.10:3430，仅放行 `192.168.18.0/24`）；magpie web 监听 0.0.0.0:3430，网关 3425 仍仅回环 |
| Alma Web UI（隧道） | `ssh -i keys/ai-vm-key -N -L 23001:127.0.0.1:23001 -J root@192.168.18.165:2222 ops@192.168.1.10` | 仅回环；手机经 Alma Relay 配对 |
| Homelab 展示页 | `http://192.168.18.165/homelab/` | R1 OpenWrt uhttpd 静态托管（`/www/homelab/`，含 `index.html`、`assets/r1-pro.png`、`README.md`）；LAN 侧可访问 `http://192.168.1.1/homelab/`；移动端为仿 HomeLab OS 的底部悬浮导航 + 卡片布局 |

> 登录密码见个人密码管理器；本文所有命令均以环境变量或占位符表示。

对应的 OpenWrt uci 配置（R1）：

```sh
# 1) 允许家庭主网段访问 OpenWrt 管理端口
uci add firewall rule
uci set firewall.@rule[-1].name='Allow-HomeLAN-Admin'
uci set firewall.@rule[-1].src='wan'
uci set firewall.@rule[-1].src_ip='192.168.18.0/24'
uci set firewall.@rule[-1].proto='tcp'
uci set firewall.@rule[-1].dest_port='22 80 443 7681'
uci set firewall.@rule[-1].target='ACCEPT'

# 2) PVE Web 端口转发
uci add firewall redirect
uci set firewall.@redirect[-1].name='PVE-Web-8006'
uci set firewall.@redirect[-1].src='wan'
uci set firewall.@redirect[-1].src_dport='8006'
uci set firewall.@redirect[-1].dest='lan'
uci set firewall.@redirect[-1].dest_ip='192.168.1.2'
uci set firewall.@redirect[-1].dest_port='8006'
uci set firewall.@redirect[-1].proto='tcp'
uci set firewall.@redirect[-1].target='DNAT'

# 3) PVE SSH 端口转发（2222 → 22）
uci add firewall redirect
uci set firewall.@redirect[-1].name='PVE-SSH-2222'
uci set firewall.@redirect[-1].src='wan'
uci set firewall.@redirect[-1].src_dport='2222'
uci set firewall.@redirect[-1].dest='lan'
uci set firewall.@redirect[-1].dest_ip='192.168.1.2'
uci set firewall.@redirect[-1].dest_port='22'
uci set firewall.@redirect[-1].proto='tcp'
uci set firewall.@redirect[-1].target='DNAT'

# 4) dropbear：main 只监听 LAN，另加 WAN 监听实例
uci set dropbear.main.Interface='lan'
uci add dropbear dropbear_wan
uci set dropbear.dropbear_wan.Interface='wan'
uci set dropbear.dropbear_wan.Port='22'
uci set dropbear.dropbear_wan.PasswordAuth='on'
uci set dropbear.dropbear_wan.RootPasswordAuth='on'

uci commit
/etc/init.d/firewall reload
/etc/init.d/dropbear restart
```

> 注意：R1 的 WAN 地址由光猫 DHCP 分配（当前 `192.168.18.165`，租期 3 天），通常按 MAC 稳定续租；如发生变化，可临时插 LAN1 查看，或在光猫后台做静态绑定。

---

## 5. 踩坑记录

| # | 坑 | 原因 / 解决 |
|---|---|---|
| 1 | 6A68 无法刷 OpenWrt | `/proc/partitions` 无 `mmcblk0`，128MB 版无 eMMC，装不下 OpenClash；归档暂停 |
| 2 | 6A68 进不去 Recovery，一直进京东登录页 | 第三方 U-Boot failsafe 不是「按 5–10 秒」，而是**灯闪 5 下（约 1s）即松手**进 Web Recovery；按到灯停进 TFTP；再久正常启动 |
| 3 | `sha256sum /dev/mtd0` 与备份不一致 | 读取 262144 字节含尾部 `0xFF` 填充；应 `head -c 229146` 后再比对 |
| 4 | 光猫下发的 DNS 无法解析 | `192.168.18.1:53` 拒答，OpenWrt WAN 显式设 `peerdns=0` + `223.5.5.5/223.6.6.6` |
| 5 | PVE 能 ping 通但无法解析域名 | `/etc/resolv.conf` 写成 `233.5.5.5`，改为 `192.168.1.1` |
| 6 | 官方源下载极慢 | `pve-firmware` 273MB 约 100KB/s；切中科大镜像后约 7.6MB/s |
| 7 | 升级后订阅弹窗又出现 | `proxmox-widget-toolkit` 被升级覆盖，重跑 `scripts/patch_nag.py` 并重启 `pveproxy` |
| 8 | R1 原厂 OpenWrt 镜像内存占用高 | 默认启用 20+ 服务（AdGuardHome 等），逐一 stop + disable，内存降至约 80MB |
| 9 | WiFi 侧 SSH 连不上 OpenWrt | dropbear 默认只监听 `192.168.1.1`，需额外增加 `Interface=wan` 实例 |
| 10 | 镜像下载中断 | 原文件所在盘符消失，重新下载；用 8 线程分片 + `curl -r` 续传并校验 SHA256 |
| 11 | archify 自动浏览器校验失败 | 本机 Chrome DevTools 管道被权限拦截；以布局指标校验（0 交叉 / 0 警告）并人工看图确认 |
| 12 | 有线调试网段与 DHCP 冲突 | 笔记本固定 `.100`，OpenWrt DHCP 池调整为 `.150–.249` |
| 13 | 官方 25.12 镜像首次启动找不到 network 配置 | 首次启动才生成默认配置，先通过串口/控制台确认，再改 LAN/WAN |
| 14 | 改 LAN 地址后整段不通 | `network.lan.ipaddr` 改了但没设 `netmask`，掩码变 `/32`；必须同时设 `255.255.255.0` |
| 15 | 重启 dropbear 后 SSH 连不上 | main 实例只绑了 IPv6 `::`；设 `dropbear.main.Interface='lan'` 并重启 |
| 16 | 装 `https-dns-proxy` 后国内断网、apk 下载失败 | 安装脚本把 dnsmasq 上游改成 Cloudflare/Google DoH；立即改为阿里/腾讯 DoH（5053/5054） |
| 17 | 装 OpenClash 时 dnsmasq 短暂中断 | 自动替换为 `dnsmasq-full`，重启瞬间解析失败，随后恢复且 DoH 上游保留 |
| 18 | 启用 BBR 时 `fq` 队列写入失败 | 内核无 `sch_fq` 模块；删除对应 sysctl，仅保留 `12-tcp-bbr.conf`，队列用 `fq_codel` |
| 19 | `fw4 check` 提示 `openclash.include` 不存在 | OpenClash 仅安装未启动，`/var/etc/openclash.include` 尚未生成；规则集仍通过，启动后自动生成 |
| 20 | 旧 VM 100 运行时 DNAT 到 `192.168.1.2` 不通 | 回程路由问题；切换到 VM 101 后 DNAT/8006/2222 均正常 |
| 21 | 上传大文件到 OpenWrt 失败 | 先用 `apk add openssh-sftp-server`，改用 SFTP 上传（`cat` 流式上传大文件会断） |

---

## 6. 目录与脚本

```text
homelab/
├── README.md                 ← 本文（仓库索引）
├── index.html                ← 静态展示页（部署到 OpenWrt /www/homelab/）
├── assets/
│   ├── r1-pro.png            ← 展示页 R1 产品图
│   ├── home-net.png          ← 拓扑图截图
│   └── home-net.html         ← archify 交互式拓扑
├── docs/
│   └── PVE-AI-Agent-实施方案.md
├── issues/                   ← Issue 草稿（0001~0005 对应 #1~#5）
├── .github/ISSUE_TEMPLATE/   ← Issue 模板
├── scripts/
│   ├── pvessh.py             ← PVE SSH 执行器（密码读 PVE_PASS 环境变量）
│   ├── owrt_ssh.py           ← OpenWrt SSH 执行器（密码读 OWRT_PASS，OWRT_HOST 可指 WAN 地址）
│   ├── patch_nag.py          ← 移除 PVE 订阅弹窗（在 PVE 上以 root 运行）
│   ├── deploy_site.py        ← 上传展示页到 OpenWrt /www/homelab/（读 OWRT_PASS）
│   └── sync_issue.sh         ← 用 gh 把 issues/*.md 发布/更新到 GitHub Issue
└── backups/                  ← 本地备份（不入库，.gitignore）
```

使用示例：

```bash
export PVE_PASS='<PVE_ROOT_PASSWORD>'
python scripts/pvessh.py 'pveversion; qm status 101'

export OWRT_HOST='192.168.18.165' OWRT_PASS='<OPENWRT_ROOT_PASSWORD>'
python scripts/owrt_ssh.py 'uptime; ip -br addr'

# 在 PVE 上执行（升级 proxmox-widget-toolkit 后需要重跑）
python3 patch_nag.py && systemctl restart pveproxy
```

---

## 7. 后续待办

- [x] **R1 OpenClash**：已灰度启用，仅代理 VM 102 `192.168.1.10`（`redir-host` + 白名单）
- [x] **AI Agent VM 102**：Tailscale 已登录、magpie 已接入 Copilot、Alma Relay 已配对并可用、Codex/Pi 已升级并绑定模型
- [ ] **6A68** 续刷 OpenWrt（或改刷轻量固件），已有 7 分区完整备份与回原厂方案
- [ ] 拿到光猫超级管理员密码后：关闭光猫 WiFi / 改桥接或做静态 DHCP 绑定，彻底固定 `192.168.18.165`
- [x] 外网远程管理：VM 102 已接入 Tailscale；其余设备可评估 ZeroTier / WireGuard
- [ ] PVE 定期备份 VM 101 与 VM 102（已有快照 `base-20261217`、`upgraded-20261223`、`upgraded-20261225`）；给 OpenWrt 做配置导出
- [ ] 确认米家极客版 `.47` 接入的是哪台 AP，必要时调整 IoT 专用 SSID
- [ ] 评估是否将 R1 改为旁路由（与主网段同网段），去掉二级 NAT
- [ ] 评估是否统一 R1 与 C52D 的 OpenWrt 版本与插件集合

---

## 8. 安全与脱敏说明

- 本仓库不包含任何明文密码、WiFi 密钥、私钥或备份固件。
- 文中的 `<PVE_ROOT_PASSWORD>`、`<OPENWRT_ROOT_PASSWORD>` 为占位符；脚本通过环境变量读取凭据。
- 如果要把其他本地笔记（如 `re-cp-02-flash-kit/` 下的刷机记录、`scripts/zte_*.py`）一并上传 GitHub，请先自行替换其中的明文密码与个人敏感信息。
- 管理入口只对家庭主网段 `192.168.18.0/24` 开放；如家中有访客网络，请确认访客网段与主网段隔离。
