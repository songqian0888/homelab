## 概览

在硬酷 R1 的 PVE 上新建一台 Ubuntu 24.04 虚拟机 **VM 102（ai-agent）**，把 Codex CLI、pi、herdr-core、magpie、Alma Server 全部跑在里面：模型统一走 magpie 网关（GitHub Copilot 订阅 + 蚂蚁数科 MaaS），手机用 Alma App 经 Relay 远程派活，家里 WiFi 可以直连 SSH 和 magpie Web，外网走 Tailscale。

整个过程从 2026-12-17 到 12-25，本文记录**架构、方案取舍、软件安装、踩坑与当前状态**。

> 更新日期：2026-12-25 · 已脱敏，不含密码、API Key、Web Key、配对 token
> 相关：#1 鲁班刷机 · #2 硬酷 R1 All-in-One · #3 家庭 Homelab 现状

---

## 一、最终架构

```mermaid
flowchart LR
    subgraph PHONE["手机 / 外出"]
        ALMAAPP["Alma Android App"]
        TSAPP["Tailscale 客户端<br/>手机 / 笔记本"]
    end

    subgraph HOME["家里主网段 192.168.18.0/24（WiFi）"]
        PC["我的电脑<br/>192.168.18.68"]
        OWRT["R1 OpenWrt VM 101<br/>WAN 192.168.18.165 · LAN 192.168.1.1<br/>OpenClash 仅代理 192.168.1.10"]
    end

    subgraph R1["硬酷 R1 · PVE 9.3.1（192.168.1.0/24）"]
        PVE["PVE 宿主机<br/>192.168.1.2:8006"]
        subgraph VM102["VM 102 · ai-agent · Ubuntu 24.04.5 · 192.168.1.10"]
            ALMA["Alma Server<br/>127.0.0.1:23001<br/>ALMA_TOOL_APPROVAL=ask"]
            HERDR["herdr-core (hc)<br/>socket /run/user/1001/herdr-core/default.sock"]
            CODEX["Codex CLI<br/>group/coding"]
            PI["pi<br/>group/daily"]
            MAGPIE["magpie<br/>网关 127.0.0.1:3425<br/>Web 0.0.0.0:3430"]
            TS["tailscaled<br/><TAILSCALE_IP>"]
        end
    end

    NET["互联网 / 模型 API<br/>OpenAI · GitHub · 蚂蚁数科 MaaS"]

    ALMAAPP -->|"Alma Relay (E2E)"| ALMA
    TSAPP -->|"Tailscale · SSH 22 / Web 3430"| TS
    PC -->|"WiFi · SSH 2223 / Web 3430"| OWRT
    OWRT -->|"DNAT → 192.168.1.10"| VM102
    OWRT -->|"DNAT 8006 / 2222"| PVE
    ALMA -->|"herdr.sock"| HERDR
    HERDR --> CODEX
    HERDR --> PI
    CODEX -->|"/v1"| MAGPIE
    PI -->|"/v1"| MAGPIE
    ALMA -->|"默认模型 magpie:group/assistant"| MAGPIE
    MAGPIE -->|"出网"| OWRT
    OWRT -->|"光猫 192.168.18.1"| NET
    TS -.->|"出站打洞"| NET
```

一句话数据流：**手机 Alma App → Alma Relay → Alma Server(23001) → herdr-core → Codex/pi 会话 → magpie(3425) → OpenWrt OpenClash（仅 VM 102 走代理）→ 光猫 → 模型 API**。

### 端口与暴露面

| 端口 | 服务 | 监听 | 访问路径 / 访问控制 |
|---:|---|---|---|
| 22/tcp | OpenSSH | `0.0.0.0` | ufw 放行 `192.168.1.0/24`、`192.168.18.0/24`、`tailscale0`；主 WiFi `ssh -p 2223 ops@192.168.18.165`；tailnet `ssh ops@<TAILSCALE_IP>` |
| 23001/tcp | Alma Server API / Web UI | `127.0.0.1` | 手机走 Alma Relay；管理用 SSH 隧道 `ssh -L 23001:127.0.0.1:23001 ops@<TAILSCALE_IP>` |
| 3425/tcp | magpie 模型网关 | `127.0.0.1` | 仅 VM 内 agent 直连 |
| 3430/tcp | magpie Web | `0.0.0.0` | ufw 放行 `192.168.18.0/24` 与 `192.168.1.0/24`；OpenWrt DNAT `3430→192.168.1.10:3430`；`http://192.168.18.165:3430/?k=<MAGPIE_WEB_KEY>` |
| 41641/udp | Tailscale | 出站 | 无入站映射 |

**光猫与 OpenWrt 均未对 22 / 23001 / 3425 / 3430 做公网端口转发**；外网只靠 Alma Relay 或 Tailscale。

---

## 二、方案设计

### 2.1 为什么是 VM 102

| 项目 | 取值 | 理由 |
|---|---|---|
| VMID / 名称 | `102` / `ai-agent` | VM 100 是旧 OpenWrt 回滚盘，VM 101 是主用 OpenWrt |
| 镜像 | Ubuntu 24.04 LTS cloud image（`noble-server-cloudimg-amd64.img`，校验 SHA256） | 与 Codex / pi / Alma 文档基线一致，cloud-init 开箱即用 |
| 机型 | q35 + OVMF（`efitype=4m`, `pre-enrolled-keys=0`） | 与 R1 现有 VM 一致 |
| CPU / 内存 | 4 vCPU（host）/ 8192 MB，`balloon=0` | 对齐参考的 Muse 快照 4C / 7.8 GiB，R1 共 16G 仍有余量 |
| 磁盘 | `local-lvm` 150G thin，virtio-scsi-single（`discard=on iothread=1 ssd=1`） | thin 实际占用约 5G，`local-lvm` 余量充足 |
| 网卡 | `net0` virtio → `vmbr0`（MAC `BC:24:11:54:91:D2`），`queues=2` | 与 PVE / OpenWrt LAN 同桥 |
| 地址 | 静态 `192.168.1.10/24`，网关/DNS `192.168.1.1` | 建前已查重（ping / ARP / DHCP 租约均空闲） |
| 其他 | `onboot=1`、`serial0: socket`、Guest Agent、`ciupgrade=0` | 开机自启 + PVE 可查询 |

### 2.2 账号分层

- **`ops`**（uid 1000，NOPASSWD sudo）：SSH 维护、装包、改配置；支持 ed25519 公钥（`keys/ai-vm-key`）与内网密码登录。
- **`agent`**（uid 1001，**无 sudo**，`linger=yes`）：运行全部 AI 服务（herdr-core / magpie / alma-server）；所有 agent 进程都不以 root 身份跑。
- sshd：`PermitRootLogin no`、`AllowUsers ops`；ufw 默认 deny incoming，仅放行内网与 tailscale0 的 22、以及内网访问 3430。
- Alma 开启 `ALMA_TOOL_APPROVAL=ask`，敏感操作需要在手机上批准；Codex 保持默认确认模式。

### 2.3 远程接入路径

| 路径 | 用途 | 说明 |
|---|---|---|
| **Alma Android + Relay**（主） | 手机在外网看会话、回消息、审批 | E2E 加密 Relay；同 Wi-Fi 时优先直连；配对二维码等同完整权限，泄露用 `alma-server pair --new-code` 重签 |
| **Tailscale + SSH**（备） | 手机 / 笔记本维护、SSH 隧道开 Alma / magpie Web UI | 仅 2 台设备入 tailnet：`ai-agent`（`<TAILSCALE_IP>` / `<TAILSCALE_MAGICDNS>`）与 `muse`（`<TAILSCALE_IP>`） |
| **内网直连**（家） | `ssh -p 2223 ops@192.168.18.165`、`http://192.168.18.165:3430/?k=<KEY>` | OpenWrt DNAT 到 VM 102，仅放行 `192.168.18.0/24` |
| 公网端口映射 | **不采用** | 光猫超管密码未知 + 23001 等同 shell 控制权，禁止暴露 |

### 2.4 出网：OpenClash 灰度只代理 VM 102

- R1 OpenWrt（VM 101）上的 OpenClash 0.48.002 + mihomo v1.19.34：`en_mode=redir-host`，`lan_ac_mode=1` + 白名单 `lan_ac_white_ips=192.168.1.10`（**必须用 `uci add_list` 写成列表**），`router_self_proxy=0`，UDP 代理开、QUIC 禁，`update=0`。
- 效果：VM 102 稳定访问 OpenAI / GitHub / Copilot；PVE、OpenWrt、`192.168.18.0/24` 管理入口全部直连不受影响；异常时 `openclash stop` 即恢复直连（只影响 VM 102 出网）。
- 代理节点后来从默认自动选择手动切到新加坡 SG5（出口 `<PROXY_EXIT_IP>`，Akari Networks）；配置无 `store-selected`，重启后可能回到自动选择（待办）。

### 2.5 模型层：magpie 统一网关 + 路由组

- 所有 agent 只连 `127.0.0.1:3425/v1`，订阅和 API Key 只在 magpie 里配置；换模型 / 换供应商只改 magpie。
- 选原生 CLI + systemd 而不是 Docker：少一层、省内存；网关只绑回环。

---

## 三、实施过程与软件安装

### 阶段 A：建 VM 102

```bash
qm create 102 --name ai-agent --machine q35 --bios ovmf --cpu host \
  --cores 4 --sockets 1 --memory 8192 --balloon 0 \
  --scsihw virtio-scsi-single --ostype l26 --onboot 1 --boot order=scsi0 \
  --serial0 socket --agent enabled=1 \
  --net0 virtio,bridge=vmbr0,firewall=0,queues=2 \
  --efidisk0 local-lvm:1,efitype=4m,pre-enrolled-keys=0

qm disk import 102 /var/lib/vz/template/iso/noble-server-cloudimg-amd64.img local-lvm
qm set 102 --scsi0 local-lvm:vm-102-disk-1,discard=on,iothread=1,ssd=1
qm resize 102 scsi0 150G
qm set 102 --ide2 local-lvm:cloudinit \
  --ciuser ops --sshkeys /root/.ssh/authorized_keys \
  --ipconfig0 ip=192.168.1.10/24,gw=192.168.1.1 --nameserver 192.168.1.1 \
  --ciupgrade 0
qm start 102
```

验收：`qm guest cmd 102 network-get-interfaces` 返回 `192.168.1.10`，VM 内 `ping 223.5.5.5`、`apt update` 正常（经 OpenWrt VM 101 出网）。

### 阶段 B：系统、账号与网络

1. 中科大 apt 源，时区 `Asia/Shanghai`，`apt full-upgrade`；装 `qemu-guest-agent git curl jq ripgrep unzip htop tmux ufw build-essential python3 python3-venv sqlite3 ffmpeg`。
2. 建 `agent` 用户（无 sudo），`loginctl enable-linger agent`；配置 sshd 与 ufw（见 2.2）。
3. Node.js v24.24.0 + npm、uv 0.13.17；全局 npm 装 Codex CLI 与 pi。
4. 目录：`/home/agent/{work,spaces,data/browser,data/agents,files,images}`。
5. 装 Tailscale 1.106.6，`tailscale up --hostname=ai-agent` 登录。

### 阶段 C：软件栈（全部 `agent` 用户，`systemd --user`）

| 组件 | 安装 / 位置 | 运行方式 |
|---|---|---|
| Codex CLI | `npm i -g @openai/codex@latest` | 由 herdr 会话按需拉起；配置 `model_provider=magpie` |
| pi | `npm i -g @earendil-works/pi-coding-agent@latest` | herdr 工作区 `work` 常驻会话（`hc:t14`） |
| herdr-core（`hc`） | `~/.local/bin/herdr-core`，软链 `hc` | `herdr-core.service`，socket `/run/user/1001/herdr-core/default.sock` |
| magpie | 官方脚本安装到 `~/.local/bin/magpie` | `magpie.service`：`magpie web --no-open --addr 0.0.0.0:3430`，网关 3425 回环；`MAGPIE_WEB_KEY` 放 `~/.config/magpie-web.env`（600） |
| Alma Server | 解压到 `/opt/alma-server`，`/usr/local/bin/alma-server` 启动器 | `alma-server.service`，`ALMA_TOOL_APPROVAL=ask`，`127.0.0.1:23001`；`alma` CLI 在 `/opt/alma-server/resources/cli/alma` |

`~/.config/systemd/user/magpie.service` 关键片段：

```ini
[Service]
Type=simple
WorkingDirectory=/home/agent
Environment=HOME=/home/agent
Environment=XDG_RUNTIME_DIR=/run/user/1001
EnvironmentFile=/home/agent/.config/magpie-web.env
ExecStart=/home/agent/.local/bin/magpie web --no-open --addr 0.0.0.0:3430
Restart=always
RestartSec=3
```

`alma-server.service` 关键片段：

```ini
[Service]
Type=simple
WorkingDirectory=/home/agent
Environment=HOME=/home/agent
Environment=XDG_RUNTIME_DIR=/run/user/1001
Environment=ALMA_TOOL_APPROVAL=ask
Environment=HERDR_SOCKET=/run/user/1001/herdr-core/default.sock
ExecStart=/usr/local/bin/alma-server serve
Restart=always
RestartSec=3
```

Alma 配对：取 relay token 后在 VM 执行 `alma-server pair --token <RELAY_TOKEN>` 出二维码，手机 Alma App 扫码；magpie Web 用 `http://127.0.0.1:3430/?k=<MAGPIE_WEB_KEY>`（远程用 SSH 隧道）。

### 阶段 D：OpenWrt DNAT（内网直连入口）

```sh
# SSH 2223 → 192.168.1.10:22
uci add firewall redirect
uci set firewall.@redirect[-1].name='VM102-SSH-2223'
uci set firewall.@redirect[-1].src='wan'
uci set firewall.@redirect[-1].src_dport='2223'
uci set firewall.@redirect[-1].dest='lan'
uci set firewall.@redirect[-1].dest_ip='192.168.1.10'
uci set firewall.@redirect[-1].dest_port='22'
uci set firewall.@redirect[-1].proto='tcp'
uci set firewall.@redirect[-1].target='DNAT'
uci set firewall.@redirect[-1].src_ip='192.168.18.0/24'

# magpie Web 3430 → 192.168.1.10:3430
uci add firewall redirect
uci set firewall.@redirect[-1].name='VM102-MAGPIE-3430'
uci set firewall.@redirect[-1].src='wan'
uci set firewall.@redirect[-1].src_dport='3430'
uci set firewall.@redirect[-1].dest='lan'
uci set firewall.@redirect[-1].dest_ip='192.168.1.10'
uci set firewall.@redirect[-1].dest_port='3430'
uci set firewall.@redirect[-1].proto='tcp'
uci set firewall.@redirect[-1].target='DNAT'
uci set firewall.@redirect[-1].src_ip='192.168.18.0/24'
```

另加对应 forward 规则（`Allow-DNAT-VM102`、`Allow-DNAT-VM102-MAGPIE`），`fw4 check` 通过后 reload。

---

## 四、模型路由：Codex / Pi / Alma 怎么选模型

### 4.1 已接入供应商

| 供应商 | 接入方式 | 可用模型（实测） |
|---|---|---|
| `copilot` | `magpie accounts add copilot`（GitHub 设备码） | Copilot Free：**仅 `copilot/gpt-4.1`、`copilot/auto` 可用**；`gpt-5.6-luna` / `gpt-6-luna` / `mai-code-2-flash` / `claude-haiku-4.5` 均返回 400 `model_not_supported`，已只暴露这两个 |
| `antdigital` | 自定义 provider：`https://maas-api.antdigital.com/v1`（OpenAI 兼容） | 后台 63 个模型中暴露 11 个：`deepseek-v4.1-flash-1214`、`deepseek-v4.1-flash-1017`、`minimax-m4`、`ling-3.2-air`、`ling-3.2-flash`、`ling-3.1-flash`、`glm-5.4`、`qwen4-max`、`kimi-k3.1-pro`、`lingsante-3.1-air-vl`、`lingsante-3.1-flash`；均支持 tool_calls |

### 4.2 路由组（`routing=order`，`stays=session`）

| 路由组 | 给谁用 | 模型顺序（前 → 后） |
|---|---|---|
| `group/coding` | **Codex** | `deepseek-v4.1-flash-1214` → `kimi-k3.1-pro` |
| `group/daily` | **Pi** | `glm-5.4` → `deepseek-v4.1-flash-1214` → `ling-3.2-air` |
| `group/assistant` | **Alma** | `deepseek-v4.1-flash-1214` → `kimi-k3.1-pro` → `glm-5.4` |
| `group/vision` | 备用 | `qwen4-max` → `lingsante-3.1-air-vl` → `deepseek-v4.1-flash-1214` |

- 绑定：`magpie codex group/coding`、`magpie pi group/daily`、`magpie alma group/assistant`；保存 profile `routed`。
- 兜底：`magpie provider fallback antdigital copilot/gpt-4.1`。
- 思路：日常主用便宜快的 `deepseek-v4.1-flash-1214`，额度耗尽或失败自动切下一个；`stays=session` 让同一会话不来回跳模型。
- 实测：`codex exec` 返回 `CODEX_GROUP_OK`，`pi -p` 返回 `PI_GROUP_OK`，网关四个 group 均返回 `GROUP_OK`；Alma 新会话默认 `magpie:group/assistant`，`/api/models` 正常返回。

---

## 五、折腾与踩坑记录

| # | 坑 | 原因 / 解决 |
|---:|---|---|
| 1 | OpenAI 登录（设备码 + 浏览器 OAuth）都跳手机号验证，无法完成 | 放弃 OpenAI 订阅，改用 GitHub Copilot：`magpie accounts add copilot`（GitHub 设备码）；Free 账号只暴露实测可用的 `gpt-4.1` / `auto` |
| 2 | magpie 升级后服务没自动重启 | 手动 `systemctl --user restart magpie`；新版 `magpie update --addr 127.0.0.1:3430` 可自行 exec 重启（PID 不变，约 1 分钟） |
| 3 | Alma 手机端提示“没有模型” | `/api/models` 为空 → `magpie alma copilot/gpt-4.1`（现改为 `group/assistant`），写入 provider `magpie` 指向 `127.0.0.1:3425/v1` |
| 4 | Alma 旧会话模型不随默认值变化 | 需在 App 内新开会话或手动切换模型 |
| 5 | `hc read pi` 读到旧会话 | 按 pane id 读取（如 `hc:t14`），不要按名字模糊匹配 |
| 6 | sshd 密码登录不生效 | cloud-init 的 `60-cloudimg-settings.conf` 覆盖了 `99-hardening.conf`，两处都改 `PasswordAuthentication yes` 并加 `AllowUsers ops` |
| 7 | mihomo API 切换节点返回 404 | 要对**代理组名**做 URL 编码（如 `瞬云-TikTok直播专线`），不是对节点名 |
| 8 | OpenClash 白名单不生效、nft 集合为空 | `lan_ac_white_ips` 必须用 `uci add_list` 写成列表，写成单值字符串无效 |
| 9 | Chrome 直接改 Bookmarks 文件后书签消失 | Chrome 同步/启动覆盖外部修改；改用临时 `--user-data-dir`（Default 用 Junction）+ CDP 在 `chrome://bookmarks/` 调 `chrome.bookmarks` API；副作用是账号登出，需重新登录 |
| 10 | OpenWrt uhttpd 对 `.webp` 返回 `application/octet-stream` | 展示页的 R1 图片转存为 `assets/r1-pro.png`（600×600，268KB），正确返回 `image/png` |
| 11 | `alma update install` 返回 `not-ready` | 它已在后台下载 266MB 安装包并自动安装重启；用 `alma update status --json` 看进度，等版本号变化即可 |
| 12 | magpie 一天内连升两版（7192→7570→7603） | 默认 `every` 渠道每个版本都推；已改 `magpie update channel stable`（每周一版）+ `magpie update auto on download 24h`；stable 当前版本低于已装版本，不会回退 |
| 13 | `magpie backup` 非交互式执行 | 用管道喂口令：`printf '<pass>\n' \| magpie backup <file>`；VM 上 `/tmp` 备份属 `agent` 且 600，`ops` 下载前需 `chmod 644`，下完删除 |
| 14 | 无头 Edge 截图后临时目录删不掉 | 残留 headless 进程占用 profile；只结束命令行含该临时目录的 `msedge.exe` 再删除 |
| 15 | 展示页移动端细节 | 参考 homelab-os 移动版：侧栏改底部悬浮玻璃导航、表头堆叠化（`data-label`）、流程箭头纵向、统计保持 2 列 |

---

## 六、当前状态与运维

### 6.1 版本清单（2026-12-25）

| 组件 | 版本 |
|---|---|
| Ubuntu | 24.04.5 LTS（内核 6.8.0-155-generic） |
| Codex CLI | 0.180.0 |
| pi | 1.11.0 |
| herdr-core | 0.1.23 |
| magpie | **0.1.7603** |
| Alma Server | **0.4.3052** |
| Tailscale | 1.106.6 |
| Node.js / uv | v24.24.0 / 0.13.17 |

三个 user 服务 `herdr-core` / `magpie` / `alma-server` 均 `enabled + active`，`agent` 已开 linger，重启 VM 自动拉起。

### 6.2 升级与备份

- **PVE 快照**：`base-20261217` → `upgraded-20261223` → `upgraded-20261225`（最新，含 magpie 0.1.7603 / Alma 0.4.3052 + Tailscale + 路由组）；`local-lvm` 余量约 346GB。升级前先打快照。
- **magpie 加密备份**：`magpie backup` 产出 `homelab/backups/magpie-backup-20261225.bak`（50.5MB，口令加密，口令存密码管理器不入库）。内容：2 个供应商及密钥、1 个 profile、18 项 agent 设置、library（1 个 MCP、20 个 skills）、311 条调用记录。**默认不含订阅登录态**（需 `--sign-ins`）。
- **更新策略**：magpie 用 `stable` 渠道 + 24h 检查自动下载（约每周一次）；Alma Server 自动更新（`ALMA_AUTO_UPDATE=0` 可关）；Codex / pi 手动 npm 升级；升级前打 PVE 快照。
- **Tailscale 设备**：`ai-agent`（`<TAILSCALE_IP>`）、`muse`（`<TAILSCALE_IP>`）；已移除旧手机 `bruce-du-nova-5-pro`。
- **内网展示页**：`http://192.168.18.165/homelab/`（R1 OpenWrt `/www/homelab/` 静态托管，单文件 HTML，含移动端适配与 R1 产品图；LAN 侧 `http://192.168.1.1/homelab/`）。OpenWrt sysupgrade 会清空 `/www/homelab/`，升级后需重传。

### 6.3 本地文件

| 文件 | 内容 |
|---|---|
| `PVE-AI-Agent-实施方案.md` | 方案全文 + 第 12 节实际部署记录 |
| `homelab/README.md` | 家庭 Homelab 总记录（设备、入口、踩坑） |
| `homelab/index.html` | 展示页源码（部署到 OpenWrt `/www/homelab/`） |
| `homelab/backups/magpie-backup-20261225.bak` | magpie 加密备份（口令另存密码管理器） |
| `re-cp-02-flash-kit/r1/vm102.py` | 经 PVE 2222 跳板执行 VM 102 命令 |
| `re-cp-02-flash-kit/r1/owrt_direct.py`、`pvessh.py` | OpenWrt / PVE 执行器 |
| `re-cp-02-flash-kit/r1/keys/ai-vm-key` | VM 102 SSH 密钥（不入库） |

---

## 七、未做 / 后续

- [ ] **Tailscale 加固**：新设备手动批准、Tailnet Lock、账号两步验证（暂缓）
- [ ] **异地 / 离线备份**：目前只有本机 + PVE 快照；后续可考虑对象存储（R2 / S3 兼容）与代码镜像（Gitea）
- [ ] 共享记忆层（如 Nowledge Mem）——暂不考虑
- [ ] 光猫超管密码拿到后固定 `192.168.18.165`（静态 DHCP 绑定）
- [ ] OpenClash 加 `store-selected`，重启后保持手动选择的节点
- [ ] Alma 工具模型（tool model）与会话内模型切换体验

---

## 八、参考

- 展示页设计参考：<https://homelab-os.yizhe.me/>
- 思路参考：<https://blog.kawa.ee/articles/c1cdaa0c-6fd0-49ae-a05d-4beeb54eef8c>（Turning a NAS into a Dev Server for Coding Agents）
- magpie：<https://usemagpie.ai/> · pi：<https://github.com/earendil-works/pi> · Alma releases：<https://github.com/yetone/alma-releases> · herdr：<https://herdr.dev/core/> · Tailscale：<https://tailscale.com/>
- 相关 issue：#1（鲁班刷 OpenWrt）、#2（硬酷 R1 PVE + OpenWrt）、#3（家庭 Homelab 现状）
