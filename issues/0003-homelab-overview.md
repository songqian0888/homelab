## 概览

当前家庭网络由 **1 台光猫（主路由）+ 2 台桥接 AP + 2 台软路由（C52D、硬酷 R1）** 组成。光猫 `192.168.18.1` 是唯一路由器与 DHCP；两台鲁班中 C52D 作为二级 NAT 运行 OpenWrt（含 OpenClash 透明代理），硬酷 R1 作为 All-in-One 跑 PVE + 官方 OpenWrt 25.12.6（VM 101）+ AI Agent 虚拟机（VM 102，Ubuntu 24.04 + Codex/pi/magpie/Alma）。所有管理入口已收敛到 R1 的 WAN 地址 `192.168.18.165` 与 C52D 的 WAN 地址 `192.168.18.70`，连家里 WiFi 即可管理，无需插网线；外网远程通过 Tailscale 与 Alma Relay。

> 更新日期：2026-12-25 · 本文已脱敏，不含任何密码、API Key、Web Key、配对 token

---

## 一、网络架构图

```mermaid
flowchart TB
    ISP["中国联通宽带<br/>光纤入户"]

    subgraph MAIN["主网段 192.168.18.0/24（光猫路由）"]
        ONT["光猫 CU_j4Fx<br/>192.168.18.1 · 路由 + DHCP<br/>WiFi CU_j4Fx"]
        AP1["中兴 CU-7E8C<br/>AP 模式 · 192.168.18.127<br/>2.4G ch6 / 5G ch149"]
        AP2["中兴 CU-C736<br/>AP 模式 · 192.168.18.126<br/>2.4G ch11 / 5G ch36"]
        C52D["OpenWrt C52D<br/>WAN 192.168.18.70 · LAN 192.168.1.1<br/>OpenWrt 25.12.5 + OpenClash"]
        PC["我的电脑<br/>WiFi 192.168.18.68<br/>有线调试 192.168.1.100"]
        TV["小米电视<br/>192.168.18.13"]
        MIJIA["米家极客版<br/>192.168.18.47"]
    end

    subgraph R1["硬酷 R1 · PVE 9.3.1 + OpenWrt + AI Agent（内网 192.168.1.0/24）"]
        HOST["硬酷 R1 硬件<br/>N6005 · 16G · 477G NVMe<br/>LAN4=WAN · LAN1-3=LAN"]
        OWRT["OpenWrt VM 101（官方 25.12.6）<br/>WAN 192.168.18.165 · LAN 192.168.1.1<br/>DNAT 8006/2222/2223/3430 · /www/homelab/<br/>OpenClash 仅代理 192.168.1.10"]
        PVE["PVE 宿主机 9.3.1<br/>192.168.1.2:8006<br/>快照 base-20261217 → upgraded-20261225"]
        VM102["VM 102 ai-agent · Ubuntu 24.04.5 · 192.168.1.10<br/>Codex 0.180.0 · pi 1.11.0 · herdr-core 0.1.23<br/>magpie 0.1.7603（3425/3430）· Alma Server 0.4.3052（23001）"]
        HOST -->|"vmbr1 桥接"| OWRT
        OWRT -->|"vmbr0 · NAT LAN"| PVE
        OWRT -->|"DNAT 2223 / 3430"| VM102
    end

    TS["Tailscale tailnet<br/>ai-agent <TAILSCALE_IP> · muse <TAILSCALE_IP>"]
    ALMA["Alma Android App"]

    ISP -->|"光纤"| ONT
    ONT -->|"网线"| AP1
    ONT -->|"网线"| AP2
    AP1 -->|"LAN1"| C52D
    ONT -->|"网线 · LAN4(WAN)"| HOST
    AP1 -.->|"WiFi"| PC
    AP1 -.->|"WiFi"| TV
    AP2 -.->|"WiFi（未确认）"| MIJIA
    PC -.->|"WiFi 管理 80/22/7681/8006/2223/3430/homelab"| OWRT
    PC -.->|"WiFi 管理 22/80"| C52D
    ALMA -.->|"Alma Relay (E2E)"| VM102
    VM102 -.->|"Tailscale 出站"| TS
```

交互式拓扑（archify，可缩放/查看节点说明）：`homelab/assets/home-net.html`，截图：`homelab/assets/home-net.png`。
静态展示页（参考 homelab-os 风格，含移动端适配）：`http://192.168.18.165/homelab/`。

---

## 二、设备清单

| 设备 | 硬件 / 型号 | 角色 | 地址 | 状态 |
|---|---|---|---|---|
| 光猫 **CU_j4Fx** | 联通光猫 | 唯一路由器 + DHCP + WiFi | `192.168.18.1` | 运行中，超管密码未知 |
| **CU-7E8C** | 中兴 ZXHN E2638 | 桥接 AP（网线回程） | `192.168.18.127` | 2.4G 信道 6 / 5G 149 |
| **CU-C736** | 中兴 ZXHN E2638 | 桥接 AP（网线回程） | `192.168.18.126` | 2.4G 信道 11 / 5G 36 |
| **C52D** | 京东云鲁班 RE-CP-02（MT7621） | 二级 NAT · OpenWrt 25.12.5 | WAN `192.168.18.70` · LAN `192.168.1.1` | 运行中，WiFi `LuBan` |
| **6A68** | 京东云鲁班 RE-CP-02（128MB 无 eMMC） | 备用 / 归档 | 原厂 `192.168.68.1`（隔离调试） | 原厂 JDCOS 4.3.1.r4308，U-Boot 已换 |
| **硬酷 R1** | iKOOLCORE R1 · N6005 4C · 16G · 477G NVMe · 4×2.5G | PVE 宿主机 + OpenWrt VM 101 + AI Agent VM 102 | WAN `192.168.18.165` · PVE `192.168.1.2` · OpenWrt `192.168.1.1` · VM 102 `192.168.1.10` | 运行中 |
| **我的电脑** | 笔记本 | 管理终端 | WiFi `192.168.18.68` · 有线 `192.168.1.100/24` | — |
| **小米电视** | 小米电视 | WiFi 终端（CU-7E8C） | `192.168.18.13` | 运行中 |
| **米家极客版** | — | IoT | `192.168.18.47` | 接入 AP 未确认 |

> Tailscale tailnet 设备：`ai-agent`（`<TAILSCALE_IP>` / `<TAILSCALE_MAGICDNS>`）、`muse`（`<TAILSCALE_IP>`）；旧手机 `bruce-du-nova-5-pro` 已移除。

---

## 三、网段与关键配置

### 主网段 `192.168.18.0/24`

- 光猫 `192.168.18.1` 是唯一路由器与 DHCP 服务器。
- 两台 ZTE E2638 均为 AP 桥接模式、网线回程，全屋二层互通。
- 光猫 DHCP 下发的 DNS（`192.168.18.1`）实测拒答，各设备均显式指定公共 DNS（`223.5.5.5` / `223.6.6.6`）。

### C52D（二级 NAT）

- OpenWrt 25.12.5（Linux 6.12.94），vantage 主题 + 中文包，apk 源为清华镜像
- eMMC `mmcblk0p4` → ext4 `/overlay`，约 55.6G 可用；已启用 swap
- OpenClash 0.48.002 + mihomo（mipsle-softfloat）内核，14 节点透明代理运行中
- 已装软件：`dnsmasq-full`、`bash`、`htop`、`curl`、`nano`、`unzip`、`openssh-sftp-server`、`coreutils`、`ip-full` 等
- LAN `192.168.1.1/24`，WiFi `LuBan`
- **WAN 侧管理规则** `Allow-HomeLAN-Admin`：wan 源 `192.168.18.0/24` → tcp 22/80 ACCEPT（`firewall.@rule[9]`），主 WiFi 下可直接管理

### 硬酷 R1（All-in-One）

- **PVE 9.3.1**，内核 `7.0.14-34-pve`，`local` 约 94G（剩 83G）+ `local-lvm` 约 349G thin（已用约 18G，余量约 331G），swap 8G
- 网络：`nic0-2`（LAN1-3）→ `vmbr0`；`nic3`（LAN4）→ `vmbr1`（WAN 接光猫）
- **VM 101 `OpenWrt-25`（当前主用）**：官方 OpenWrt 25.12.6（`r33311-981c978eff`，内核 6.12.112，firewall4/nftables + apk），q35 + OVMF，2 vCPU / 2GB，virtio-scsi 1G，`net0`→`vmbr0`、`net1`→`vmbr1`，`onboot=1`
  - LAN `192.168.1.1/24`，DHCP 池 `192.168.1.150–249`
  - WAN DHCP → `192.168.18.165/24`（原 `.164` 已弃用）；WAN DNS `peerdns=0` + `223.5.5.5` / `223.6.6.6`
  - 转发：软件 flow offloading（flowtable `ft`）；**无 FullCone**（已接受）
  - 中文界面 `luci-i18n-base-zh-cn` / `firewall-zh-cn`，`luci.main.lang=zh_cn`；apk 源 `mirrors.ustc.edu.cn/openwrt`
  - 主题：MaoFan 猫点饭 1.3.0（`luci.main.mediaurlbase=/luci-static/maofan`）
  - 国内工具：`https-dns-proxy`（阿里 DoH `dns.alidns.com:5053` + 腾讯 DoH `doh.pub:5054`，dnsmasq `noresolv` 指向上游）、`luci-app-ttyd`（`0.0.0.0:7681`）、`luci-app-upnp` + `miniupnpd-nftables`（双 NAT 下端口转发不可用，预期）、`luci-app-nlbwmon`、`luci-app-watchcat`（ping 223.5.5.5）、`luci-app-wol`、`kmod-tcp-bbr`（默认 bbr，队列 fq_codel）、NTP 改 `ntp.aliyun.com` / `ntp.tencent.com` / `cn.pool.ntp.org`
  - 基础工具：`bash`、`htop`、`curl`、`nano`、`unzip`、`openssh-sftp-server`、`coreutils`、`coreutils-nohup`、`ip-full`、`terminfo`、`ca-certificates`
  - **OpenClash 0.48.002：已灰度启用**（订阅复制自 C52D，`/etc/openclash/config/sub.yaml`，`en_mode=redir-host`，`lan_ac_mode=1` + 白名单 `lan_ac_white_ips=192.168.1.10`，`router_self_proxy=0`，UDP 代理开、QUIC 禁，`update=0`；内核 mihomo v1.19.34 位于 `/etc/openclash/core/clash_meta`）。**只代理 VM 102**，PVE / OpenWrt / 主网段直连；当前手动切到新加坡 SG5 节点（出口 `<PROXY_EXIT_IP>`），配置无 `store-selected`，重启后可能回到自动选择。配置备份 `/root/openclash.config.bak.20261217`，回滚 `openclash stop` 即恢复直连（仅影响 VM 102 出网）
  - 防火墙：`Allow-HomeLAN-Admin` 放行 `192.168.18.0/24` 的 22/80/443/7681；DNAT `PVE-Web-8006`、`PVE-SSH-2222`、`VM102-SSH-2223`（→ `192.168.1.10:22`）、`VM102-MAGPIE-3430`（→ `192.168.1.10:3430`），均限源 `192.168.18.0/24`，配套 forward 规则 `Allow-DNAT-VM102` / `Allow-DNAT-VM102-MAGPIE`
  - **静态展示页**：`/www/homelab/{index.html,README.md,assets/r1-pro.png}`，uhttpd 直接托管，主 WiFi `http://192.168.18.165/homelab/`、LAN 侧 `http://192.168.1.1/homelab/`；单文件 HTML，移动端为仿 homelab-os 的底部悬浮导航 + 卡片布局；sysupgrade 会清空 `/www/homelab/`，升级后需重传
  - 根分区 990.5M，已用约 136M（14%）
- **VM 102 `ai-agent`（AI Agent 运行环境，详见 #4）**：Ubuntu 24.04.5 LTS（内核 6.8.0-155-generic），q35 + OVMF，4 vCPU / 8192 MB（`balloon=0`），`local-lvm` 150G thin（virtio-scsi-single，discard/iothread/ssd），`net0` virtio → `vmbr0`（MAC `BC:24:11:54:91:D2`），静态 `192.168.1.10/24`（网关/DNS `192.168.1.1`），`onboot=1`，Guest Agent，cloud-init（`ciuser=ops`）
  - 用户：`ops`（uid 1000，NOPASSWD sudo，SSH 维护，支持密钥 + 内网密码）、`agent`（uid 1001，无 sudo，`linger=yes`，运行全部 AI 服务）
  - sshd：禁 root，仅 `AllowUsers ops`；ufw 默认拒绝入站，放行 `192.168.1.0/24`、`192.168.18.0/24`、`tailscale0` 的 22，以及 `192.168.18.0/24`、`192.168.1.0/24` 的 3430
  - 软件栈：Node.js v24.24.0、uv 0.13.17、Codex CLI 0.180.0、pi 1.11.0、herdr-core 0.1.23、magpie 0.1.7603、Alma Server 0.4.3052、Tailscale 1.106.6
  - 常驻服务（`systemd --user`，agent）：`herdr-core.service`（socket `/run/user/1001/herdr-core/default.sock`）、`magpie.service`（网关 `127.0.0.1:3425`，Web `0.0.0.0:3430`，`MAGPIE_WEB_KEY` 在 `~/.config/magpie-web.env` 600）、`alma-server.service`（`127.0.0.1:23001`，`ALMA_TOOL_APPROVAL=ask`，Web UI 内置无鉴权）；`tailscaled`（systemd，enabled/active，Tailscale IP `<TAILSCALE_IP>`）
  - 模型层：magpie 已接入 `copilot`（Copilot Free，仅暴露 `copilot/gpt-4.1`、`copilot/auto`）与 `antdigital`（蚂蚁数科 MaaS，`https://maas-api.antdigital.com/v1`，暴露 11 个模型）；路由组 `group/coding`（Codex）、`group/daily`（Pi）、`group/assistant`（Alma）、`group/vision`（备用），`fallback antdigital copilot/gpt-4.1`，profile `routed`；Codex/Pi/Alma 分别绑定前三个路由组
  - 远程入口：Alma Android 经 Relay 已配对（主路径）；Tailscale + SSH（`ssh ops@<TAILSCALE_IP>`）；内网 `ssh -p 2223 ops@192.168.18.165`、`http://192.168.18.165:3430/?k=<MAGPIE_WEB_KEY>`
  - 快照：`base-20261217`、`upgraded-20261223`、`upgraded-20261225`；magpie 加密备份 `homelab/backups/magpie-backup-20261225.bak`（口令存密码管理器）
  - 更新策略：magpie 用 `stable` 渠道（每周一版）+ 24h 检查自动下载；Alma Server 自动更新；Codex / pi 手动 npm 升级；升级前打 PVE 快照
- **VM 100 `OpenWrt`（回滚保留）**：原厂 iKOOLCORE 22.03.9（内核 6.1.20，FullCone + 21 个预装服务已禁用），已关机、`onboot=0`，磁盘保留
- PVE 优化：中科大镜像源、`pve-no-subscription`、去订阅弹窗补丁、`vm.swappiness=10`、`/etc/resolv.conf` 指向 `192.168.1.1`

### 无线信道优化

| AP | 频段 | 优化前 | 优化后 |
|---|---|---|---|
| CU-7E8C | 2.4G | 自动（8） | **6** / 20MHz |
| CU-7E8C | 5G | 自动（44） | **149** / 80MHz |
| CU-C736 | 2.4G | 自动（9） | **11** / 20MHz |
| CU-C736 | 5G | 36 | 36（保持） |

三家 AP 的 2.4G 分别落在 1 / 6 / 11，互不重叠。

---

## 四、管理入口（WiFi 侧即可访问）

| 管理对象 | 入口 | 说明 |
|---|---|---|
| R1 OpenWrt LuCI | `http://192.168.18.165` | 防火墙仅放行 `192.168.18.0/24` 的 22/80/443/7681 |
| R1 OpenWrt SSH | `ssh root@192.168.18.165` | dropbear `wan` 监听实例（main 仅监听 LAN） |
| R1 Web 终端 ttyd | `http://192.168.18.165:7681` | `luci-app-ttyd` |
| R1 PVE Web | `https://192.168.18.165:8006` | DNAT → `192.168.1.2:8006` |
| R1 PVE SSH | `ssh -p 2222 root@192.168.18.165` | DNAT 2222 → `192.168.1.2:22` |
| AI Agent VM 102 SSH | `ssh -p 2223 ops@192.168.18.165` | DNAT 2223 → `192.168.1.10:22`，仅放行 `192.168.18.0/24`；支持密码 + 密钥 |
| magpie Web | `http://192.168.18.165:3430/?k=<MAGPIE_WEB_KEY>` | DNAT 3430 → `192.168.1.10:3430`；网关 3425 仍仅回环 |
| Alma Web UI（隧道） | `ssh -i keys/ai-vm-key -N -L 23001:127.0.0.1:23001 -J root@192.168.18.165:2222 ops@192.168.1.10` | 仅回环；手机经 Alma Relay 配对 |
| Homelab 展示页 | `http://192.168.18.165/homelab/` | R1 OpenWrt `/www/homelab/` 静态托管（LAN 侧 `http://192.168.1.1/homelab/`） |
| Tailscale SSH | `ssh -i keys/ai-vm-key ops@<TAILSCALE_IP>` | 外网远程（tailnet 内，MagicDNS `<TAILSCALE_MAGICDNS>`） |
| C52D LuCI | `http://192.168.18.70` | 仅放行 `192.168.18.0/24` 的 22/80 |
| C52D SSH | `ssh root@192.168.18.70` | 同上 |

> 有线调试入口保留：R1 OpenWrt `http://192.168.1.1`、PVE `https://192.168.1.2:8006`。密码见个人密码管理器，不在仓库中记录。
> Chrome 书签栏已建 `Homelab`（内网 Web 入口）与 `Homelab_ssh`（SSH 入口）两个文件夹。

---

## 五、关键踩坑

**网络 / 路由 / OpenWrt（2026-12-17）**

- 官方 25.12 镜像首次启动才生成 network 配置；改 LAN 地址时必须同时设 `netmask=255.255.255.0`，否则掩码变 `/32` 整段不通
- dropbear main 重启后只绑 IPv6 `::` → 设 `Interface=lan`，另建 `dropbear.wan` 实例
- 装 `https-dns-proxy` 会把 dnsmasq 上游改成 Cloudflare/Google DoH，国内 DNS 直接断（apk 都下不了）→ 立即改阿里/腾讯 DoH
- 装 OpenClash 时 `dnsmasq` 被自动替换为 `dnsmasq-full`，重启瞬间解析失败，随后恢复
- 内核无 `sch_fq` 模块，BBR 只启用拥塞控制，队列保持 `fq_codel`
- OpenClash 仅安装未启动时，`firewall.openclash` include 指向的 `/var/etc/openclash.include` 不存在，`fw4 check` 仅告警；启动后会自动生成
- 旧 VM 100 运行时 DNAT 到 `192.168.1.2` 不通（回程路由），切到 VM 101 后正常
- 上传大文件到 OpenWrt 前先装 `openssh-sftp-server`，用 SFTP 而非 `cat` 流式写入
- OpenClash 白名单不生效、nft 集合为空：`lan_ac_white_ips` 必须用 `uci add_list` 写成列表，单值字符串无效
- mihomo API 切换节点返回 404：要对**代理组名**做 URL 编码（不是节点名）

**AI Agent / 内网直连（2026-12-17 ~ 12-25，详见 #4）**

- OpenAI 登录（设备码 + 浏览器 OAuth）都跳手机号验证 → 改用 GitHub Copilot 订阅；Copilot Free 仅 `gpt-4.1` / `auto` 可用
- Alma 手机端提示“没有模型”：`/api/models` 为空 → `magpie alma <model>` 写入 provider `magpie` 指向 `127.0.0.1:3425/v1`；旧会话不随默认模型变化，需新开会话或手动切换
- sshd 密码登录不生效：cloud-init 的 `60-cloudimg-settings.conf` 覆盖 `99-hardening.conf`，两处都要改
- `magpie update` 默认 `every` 渠道更新过频（一天连升两版）→ 改 `stable` 渠道 + 24h 检查
- `alma update install` 返回 `not-ready` 是正常的：它在后台下载并自动安装重启，用 `alma update status --json` 看进度
- Chrome 直接改 `Bookmarks` 文件会被同步覆盖 → 用临时 `--user-data-dir` + CDP 调 `chrome.bookmarks` API 写入；副作用是账号登出，需重新登录
- OpenWrt uhttpd 对 `.webp` 返回 `application/octet-stream` → 展示页 R1 图片转存 PNG（`image/png`）
- `magpie backup` 可用管道喂口令非交互执行；备份含密钥，注意权限与口令保管

---

## 六、待确认 / 待办

- [x] R1 OpenClash：已灰度启用，仅代理 VM 102 `192.168.1.10`（`redir-host` + 白名单）
- [x] 外网远程管理：Tailscale 已登录（`ai-agent` `<TAILSCALE_IP>`、`muse` `<TAILSCALE_IP>`；旧手机已移除）
- [x] Homelab 展示页上线 `http://192.168.18.165/homelab/`（移动端适配 + R1 产品图本地化）
- [x] PVE 快照：VM 102 已有 `base-20261217`、`upgraded-20261223`、`upgraded-20261225`；magpie 已加密备份
- [ ] 米家极客版 `.47` 接入的是哪台 AP（CU-7E8C 还是 CU-C736）
- [ ] 光猫超管密码拿到后固定 `192.168.18.165`（静态 DHCP 绑定），并考虑关闭光猫 WiFi
- [ ] 6A68 续刷 OpenWrt 或回原厂作为备用 AP（详见 #1）
- [ ] PVE 定期备份 VM 101 与 OpenWrt 配置（VM 102 已有快照；OpenWrt 待做配置导出）
- [ ] Tailscale 加固：新设备手动批准、Tailnet Lock、账号两步验证（暂缓）
- [ ] 异地 / 离线备份（对象存储、代码镜像）
- [ ] OpenClash 加 `store-selected`，重启后保持手动选择的节点
- [ ] 评估统一 R1 与 C52D 的 OpenWrt 版本与插件集合

---

## 七、相关记录

- #1 两台京东云鲁班 RE-CP-02 刷 OpenWrt 记录（C52D 现状补充见文末）
- #2 硬酷 R1 折腾 All-in-One：PVE 9.3.1 + OpenWrt（迁移官方 25.12.6 记录见文末）
- #4 硬酷 R1 AI Agent 实践：PVE VM 102 + magpie + Codex/Pi + Alma 手机远程接入（架构 / 方案 / 安装 / 折腾记录）
- 本地文档：`homelab/README.md`、`homelab/index.html`、`PVE-AI-Agent-实施方案.md`、`homelab/assets/home-net.png`、`homelab/assets/home-net.html`、`homelab/backups/`
