# PVE AI Agent 虚拟机与手机远程接入 · 实施方案

> 更新日期：2026-12-17
> 适用环境：硬酷 R1（N6005 4C / 16G / 477G NVMe）· PVE 9.3.1 · OpenWrt 25.12.6（VM 101，WAN `192.168.18.165`）
> 本方案综合了三份材料：本文档作者版、`G:\bruce_ai_codex\PVE-AI-Agent-远程接入方案.md` / `PVE-AI-Agent-部署方案.md`，以及 Meta Muse 云主机快照（[duylatwork/cloud_info#1](https://github.com/duylatwork/cloud_info/issues/1)），并按当前实时检查结果校准。

---

## 0. 结论摘要

- 在 R1 的 PVE 上新建 **VM 102（`ai-agent`）**：Ubuntu 24.04 LTS cloud image，**4 vCPU / 8 GB / 150 GB thin**（对齐 Muse 快照的 4C / 7.8 GiB / 150 GB），单网卡 `vmbr0`，静态 `192.168.1.10/24`，网关/DNS `192.168.1.1`，`onboot=1`，Guest Agent 开启。
- VM 内软件栈：
  - **herdr-core**（`hc`）常驻终端运行时，Codex CLI 与 pi 在 pane 中持续运行；
  - **Alma Server**（`127.0.0.1:23001`）读取 herdr socket，**Alma Android App** 经 Relay（E2E）或同网直连，作为主用手机入口；
  - **magpie**（`127.0.0.1:3425`）作为统一模型网关，ChatGPT/Copilot 订阅与各家 API Key 都在这里填，Codex/pi 只指向它；
  - **Tailscale** 作为补充通道，供手机 SSH、DSH Go、herdr-mobile、维护与 Web UI 隧道使用；
  - **dsh-go / herdr-mobile** 为可选备选客户端，不改变主路径。
- 在 R1 的 OpenWrt 上**灰度启用 OpenClash**：访问控制只代理 VM 102（`192.168.1.10`），PVE 与管理网段直连，不影响现有 WiFi 管理入口；用于 VM 稳定访问 OpenAI/Copilot/GitHub。
- 所有敏感端口（22 / 23001 / 3425 / 3430）**均不做公网端口转发**；手机在外网靠 Alma Relay 或 Tailscale。

---

## 1. 现状核对（2026-12-17 实测）

| 项目 | 实测结果 |
|---|---|
| PVE | 9.3.1，内核 `7.0.14-34-pve`；VM 100（22.03.9）stopped，VM 101（OpenWrt 25.12.6）running |
| 内存 | 总计 15770 MB，已用 2391 MB，可用约 13.4 GB |
| 存储 | `local` 98 GB（剩 87 GB）；`local-lvm` 365 GB thin（已用 0.16%） |
| 目标地址 | `192.168.1.10` ping 无响应、ARP 无记录、DHCP 租约空 → **未被占用** |
| OpenWrt LAN | `192.168.1.1/24`，DHCP 池 `.150–.249`；PVE `192.168.1.2` |
| OpenClash | 已装 0.48.002 + mihomo v1.19.34，`enabled=1` 返回未启用、`enable=0`、`/etc/openclash/config/` 为空、`en_mode=fake-ip` |
| 公网可达性 | 光猫为唯一路由器（超管密码未知），R1 为二级 NAT → 无公网端口转发，外网访问只能靠 Relay 或 Tailscale |

> 注意：`G:\bruce_ai_codex` 两份文档中「已有 OpenWrt VM 100」的记录已过时——当前主用是 VM 101（官方 25.12.6，WAN `192.168.18.165`）。

---

## 1.5 参考：Meta Muse 云主机快照要点与本地映射

来源：[duylatwork/cloud_info#1](https://github.com/duylatwork/cloud_info/issues/1)（2026-12-17 采集的「Archer 控制台」快照，已脱敏）。

| 维度 | Muse 云主机快照 | 本地方案映射 |
|---|---|---|
| 系统 / 内核 | Ubuntu 24.04.5 LTS，Linux 7.0.0-57-generic，x86_64 | **Ubuntu 24.04 LTS cloud image**（一致） |
| CPU / 内存 | 4 核 / 约 7.8 GiB | **4 vCPU / 8 GB**（一致） |
| 磁盘 | 150 GB，已用 1.1 GB（148 GB 可用） | **150 GB thin**（`local-lvm` 余量 365 GB，thin 实际占用很小） |
| 时区 | Asia/Singapore | Asia/Shanghai（国内使用） |
| 用户 | `Bruce`（单一用户） | `ops`（sudo 维护）+ `agent`（无 sudo 跑 agent），更保守 |
| 运行时 | Python 3.12.3、Node v24.22.1、npm 10.9.4、Git 2.43.0、curl 8.5.0、jq 1.7、Bash 5.2.21、GCC 13.3.0、FFmpeg 8.1.2、SQLite 3.45.1 | 同基线：Python 3.12、**Node 24 LTS**、npm、git、curl、jq、bash、build-essential/GCC、**ffmpeg**、sqlite3（另加 ripgrep/unzip/tmux/htop/ufw/qemu-guest-agent） |
| 数据布局 | Spaces 数据 732 MB、浏览器数据 136 MB、Agents 65 MB、你的文件 27 MB、Feed 22 MB、头像 13 MB、生成图片 8 MB | `/home/agent/` 下按用途分目录：`work/`（项目与 spaces）、`data/browser/`、`data/agents/`、`files/`、`images/`；Alma/herdr/magpie 各自数据目录 |
| 助手能力 | 59 个系统 skills + 2 个自定义 skills；Gmail / Drive / GitHub / Muse Mail 连接器；内置浏览器、Spaces、Feed、头像、记忆 | Alma 自带 skills / MCP / 浏览器 / artifacts / memory / 定时任务；连接器用 MCP 或 CLI（GitHub、Gmail 等按需接入）；Codex/pi 作为编码 agent 主力 |
| 模型 | Meta Muse Spark 1.3（Muse 自有模型） | 不依赖 Muse 模型：**magpie** 统一路由 ChatGPT/Codex、Copilot 与各家 API Key |
| 安全组件 | Muse Sentinel、独立凭据存储、敏感操作审批（未公开细节） | 用 PVE 隔离 + `agent` 无 sudo + `ALMA_TOOL_APPROVAL=ask` + Codex 确认 + Tailscale/Relay 访问控制做近似分层，**不宣称等价** |
| 形态 | 云端托管 VM，产品层控制台 | 家庭 PVE 自托管 VM，手机端 Alma + 备选客户端 |

> 结论：快照印证了「Ubuntu 24.04 + 4C/8G/150G + 基础工具链」这条基线；差异主要是 Muse 的产品层能力（Spark 模型、Sentinel、59 个内置 skills、Spaces/Feed 等），本地方案用 Alma + herdr + magpie + Codex/pi 近似覆盖，安全上按自托管条件加固。

---

## 2. 两版方案对比与取舍

| 维度 | 另一份方案 | 本方案原稿 | 最终采纳 |
|---|---|---|---|
| 系统 | Ubuntu 24.04 LTS | Debian 13 | **Ubuntu 24.04 LTS**（与 Codex/Pi/Alma 文档一致，cloud image 成熟） |
| 规格 | 2 vCPU / 6–8 GB / 100 GB | 4 vCPU / 6 GB / 40 GB | **4 vCPU / 8 GB / 150 GB thin**（对齐 Muse 快照 4C/7.8G/150G；主机余量充足） |
| 地址 | 建议 `192.168.1.10`（先查重） | `192.168.1.3` | **`192.168.1.10`**（已查重空闲） |
| Magpie | Docker 网关模式（3425/3430 回环） | 原生 CLI/TUI | **原生 CLI/TUI 为主**（少一层、省内存），Docker 作为备选；均只绑 `127.0.0.1` |
| 主手机入口 | Alma Server + Relay | 同左 | **同左**（Alma Android） |
| 备选入口 | DSH Go（Tailscale+SSH）、herdr-mobile | Herdr 官方 App、dsh-go | **Tailscale + SSH 作为统一备选通道**，DSH Go / herdr-mobile 按需启用 |
| 出网代理 | 未涉及 | 建议启用 R1 OpenClash | **采纳并细化：灰度仅代理 VM 102**，管理网段与 PVE 直连 |
| 安全 | 独立 `agent` 无 sudo、`ALMA_TOOL_APPROVAL=ask`、不转发端口、加密备份 | 同左 | **全部采纳** |
| 备份/验收 | 有阶段验收与暴露面检查 | 有步骤清单 | **合并为分阶段验收表（见第 8 节）** |

---

## 3. 最终架构

```text
Alma Android ──Alma Relay (E2E) / 同网直连── Alma Server (127.0.0.1:23001)
                                                  │  herdr.sock
DSH Go / herdr-mobile ──Tailscale + SSH:22──┐     ▼
                                            ├─ herdr-core (hc) ── Codex CLI / pi（常驻 pane）
维护/Web UI ──SSH 隧道 / Tailscale──────────┘          │
                                                        ▼  API 请求
                                              magpie 网关 (127.0.0.1:3425)
                                                        │
                                                        ▼
                                         OpenWrt VM 101（OpenClash 仅代理 192.168.1.10）
                                                        │
                                              光猫 192.168.18.1 → 互联网 / 模型 API
```

### 3.1 VM 102 规划

| 项目 | 值 |
|---|---|
| VMID / 名称 | `102` / `ai-agent` |
| 镜像 | Ubuntu 24.04 LTS cloud image `noble-server-cloudimg-amd64.img`（`/var/lib/vz/template/iso/`，国内镜像站下载并校验 SHA256） |
| 机型 / 固件 | q35 + OVMF（`efitype=4m`, `pre-enrolled-keys=0`） |
| CPU / 内存 | 4 vCPU（host）/ 8192 MB，`balloon=0` |
| 磁盘 | `local-lvm`，150 GB thin，virtio-scsi-single，`discard=on iothread=1 ssd=1` |
| 网卡 | 单网卡 `net0` → `vmbr0`，virtio，`queues=2`，`firewall=0` |
| 地址 | 静态 `192.168.1.10/24`，网关 `192.168.1.1`，DNS `192.168.1.1`（cloud-init `ipconfig0`） |
| 其他 | `onboot=1`，`serial0: socket`，`agent enabled=1`，`ciupgrade=0` |
| 用户 | 管理员 `ops`（sudo、仅密钥 SSH）；运行账号 `agent`（无 sudo，跑全部 agent 与 Alma/herdr） |

### 3.2 端口与暴露面

| 端口 | 服务 | 绑定 / 访问控制 |
|---:|---|---|
| 22/tcp | OpenSSH（含 DSH Go Host 管理） | 仅允许 `tailscale0` 与 `192.168.1.0/24`（ufw） |
| 23001/tcp | Alma Server Web/API | 只监听 `127.0.0.1`；手机走 Relay；管理用 SSH 隧道 |
| 3425/tcp | magpie 模型网关 | 只监听 `127.0.0.1`；VM 内 agent 直连 |
| 3430/tcp | magpie Web（若启用） | 只监听 `127.0.0.1`；SSH 隧道访问 |
| 41641/udp | Tailscale（出站/打洞） | 出站，无需入站映射 |

**不在光猫或 OpenWrt 上为 22 / 23001 / 3425 / 3430 做任何端口转发。**

---

## 4. 远程接入路径

### 4.1 主路径：Alma Android + Alma Server（Relay）

1. VM 内启动 `herdr-core` 与 `alma-server`（systemd user service + `loginctl enable-linger agent`）。
2. 在 [community.alma.now/connect-desktop](https://community.alma.now/connect-desktop) 取 relay token（需你登录），在 VM 执行 `alma-server pair --token <token>`，打印配对二维码。
3. Android 安装 Alma APK（[yetone/alma-releases](https://github.com/yetone/alma-releases) 最新 `android-*` 版本），扫码配对。
4. 手机可在外网（蜂窝）经 Relay 访问；在同 Wi-Fi 时若可直连会优先直连。**配对二维码/链接等同于完整权限**，只在本人手机扫码，泄露后 `alma-server pair --new-code` 重签。
5. 管理 Web UI：`ssh -N -L 23001:127.0.0.1:23001 agent@<VM_TAILSCALE_IP>`，浏览器打开 `http://127.0.0.1:23001`。

### 4.2 补充通道：Tailscale + SSH

- VM 与 Android 手机都安装 Tailscale 并登录同一 tailnet（登录需你浏览器授权一次）。
- 用途：
  - **DSH Go**（可选）：App 内添加主机 → 填 VM 的 Tailscale IP → 由 App 通过 SSH 部署/启动 standalone Agent Host（需要 VM 已装 `@deepseek-ai/dsh` 或由 App 托管安装）；
  - **herdr-mobile**（可选第三方 Android 客户端，SSH 连 herdr-core）；
  - 手机 Termux / 维护 SSH、SSH 隧道访问 Alma/magpie Web UI。
- 避免两个客户端同时控制同一个 agent 会话：Alma 管一组，DSH Go/herdr-mobile 另开独立会话。

### 4.3 不采用的路径

- 光猫/OpenWrt 端口映射到公网：光猫超管未知且不安全，放弃。
- 把 Alma Server 绑到 `0.0.0.0` 或反代公网：23001 等于 shell 控制权，禁止。

---

## 5. 模型层：magpie 配置

| 项目 | 方案 |
|---|---|
| 安装 | 官方脚本装终端版：`curl -fsSL https://usemagpie.ai/install.sh \| sh -s -- --tui`（或 Docker 官方镜像，`/config` 持久化卷，`127.0.0.1:3425` / `3430` 映射到回环） |
| 账号发现 | 默认会读取 Codex 等 agent 登录信息；如不想自动读取，`magpie accounts discovery off`，全部手工加 provider |
| 你填入的内容 | ChatGPT（Codex 订阅登录）、Copilot 订阅；DeepSeek / Kimi / GLM / OpenRouter 等 API Key（按需） |
| 路由 | 建路由组做额度耗尽自动切换（如 `codex → deepseek/kimi`）；profile 保存一套配置 |
| 接入 agent | `OPENAI_BASE_URL=http://127.0.0.1:3425/v1`、`OPENAI_API_KEY=<独立 gateway key>`；或直接用 `magpie codex …` / `magpie pi …` 包装命令 |
| 隐私脱敏 | 默认关闭；建议开启并按需配置（失败即 503，不落盘） |
| 验证 | 停掉 magpie 后 Codex/pi 请求应失败，启动后恢复 → 证明流量确实经过网关 |
| 注意 | magpie 不是沙箱，权限边界仍靠 VM + `agent` 无 sudo + 审批；`3425` 不对外 |

> Codex 订阅登录回调 `localhost:1455`：在无桌面环境下，把登录链接在电脑浏览器打开，回调页地址复制回登录对话框，或临时 `ssh -L 1455:127.0.0.1:1455` 转发。Magpie 的订阅登录同理需浏览器与 loopback 共享（用 SSH 隧道访问其 Web/CLI 流程）。

---

## 6. R1 OpenClash 启用方案（仅代理 VM 102）

目标：让 VM 102 稳定访问 OpenAI / GitHub / Copilot，同时**不改变** PVE、OpenWrt 自身和 `192.168.18.0/24` 管理通道。

| 步骤 | 内容 |
|---|---|
| 1. 准备配置 | 从 C52D（已在运行 OpenClash 0.48.002，14 节点）导出订阅链接或 `config.yaml`，上传到 R1 `/etc/openclash/config/`（你提供订阅，或授权我经 C52D 读取导出） |
| 2. 备份 | PVE 侧给 VM 101 打快照；备份 `/etc/config/openclash`、`/etc/config/firewall`、`/etc/config/dhcp`、`/etc/config/network` |
| 3. 访问控制 | 只让 `192.168.1.10` 走代理（OpenClash「访问控制」仅允许该 IP，或绕过 `192.168.1.2` 与 `192.168.18.0/24`）；`en_mode=fake-ip`（当前默认） |
| 4. DNS | OpenClash 接管 dnsmasq 上游（`7874`）做 fake-ip；保留国内 DNS `223.5.5.5/223.6.6.6` 作 fallback；现有 `https-dns-proxy`（5053/5054）在 OpenClash 启用后不再作为上游，验证 `nslookup` 正常即可 |
| 5. 启动 | `uci set openclash.config.enable='1'; uci commit openclash; /etc/init.d/openclash start`（或 LuCI 启动）；此时 `firewall.openclash` 的 include 文件自动生成，`fw4 check` 告警消失 |
| 6. 验证 | VM 102 内：`curl -I https://api.openai.com`、`curl -I https://github.com`、`curl -I https://www.baidu.com`（应直连/走国内）；同时从主 WiFi 验证 `http://192.168.18.165`、`https://192.168.18.165:8006`、`ssh -p 2222` 仍正常 |
| 7. 回滚 | 若管理入口异常：`/etc/init.d/openclash stop`；必要时 `uci set openclash.config.enable='0'`；PVE 快照可整体回退 |

> 若你暂时不想启用 OpenClash：备选是在 VM 内配置代理环境变量指向可用代理；但既然 C52D 已有可用节点，R1 直接启用最干净。

---

## 7. 安装与配置步骤（详细）

### 阶段 A：建 VM 102

1. 下载并校验 Ubuntu 24.04 cloud image 到 PVE `/var/lib/vz/template/iso/`（优先国内镜像站，核对官方 SHA256）。
2. 创建 VM（参考命令，MAC/磁盘 ID 由 PVE 自动分配）：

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

3. 验收：PVE 控制台 / SSH 可登录；`ping 223.5.5.5`、`apt update` 正常（经 OpenWrt VM 101 出网）；`qm guest cmd 102 network-get-interfaces` 返回 `192.168.1.10`。

### 阶段 B：系统与账号

1. 换源（中科大/清华）、时区 `Asia/Shanghai`、`apt full-upgrade`；按 Muse 基线安装：`qemu-guest-agent git curl jq ripgrep unzip htop tmux ufw build-essential python3 python3-venv sqlite3 ffmpeg`（Python 3.12 系统自带）。
2. 建 `agent` 用户（无 sudo）；`ops` 仅密钥 SSH（`PasswordAuthentication no`）；`ufw` 默认 deny incoming，放行 `tailscale0` 与 `192.168.1.0/24` 的 22。
3. Node.js 24 LTS（对齐 Muse 的 v24.22.1；NodeSource 或 nvm，系统级装给 `agent` 可用）、`uv`（Python 工具）、`npm i -g @openai/codex`（或官方安装脚本）。
4. 安装 pi（按官方文档，装到 `agent` 用户），记录版本号形成清单；目录按用途建好：`~/work`、`~/spaces`、`~/data/browser`、`~/data/agents`、`~/files`、`~/images`。
5. 安装 Tailscale：`curl -fsSL https://tailscale.com/install.sh | sh && sudo tailscale up`（你打开授权链接登录）；确认手机与 VM 在同一 tailnet 且 `tailscale ping` 通。

### 阶段 C：magpie

1. 以 `agent` 用户安装 magpie 终端版；`systemctl --user` 托管或 `nohup` 常驻（并 `enable-linger agent`）。
2. `magpie provider add ...`：ChatGPT/Codex 订阅、Copilot、DeepSeek/Kimi/GLM 等；建路由组。
3. 验证 `curl http://127.0.0.1:3425/v1/models` 返回模型列表；配置独立 gateway key。

### 阶段 D：Codex / pi 接入 magpie

1. 给 `agent` 设置环境变量（`~/.bashrc` / `~/.profile`）或使用 `magpie codex` / `magpie pi` 包装命令。
2. 交互式跑通一次 `codex` 与 `pi`（在 `~/work/<project>` 下），确认请求经 magpie（可临时停 magpie 验证失败）。
3. 保留 Codex 的审批/确认模式，不用 `--dangerously-bypass-approvals` 之类参数。

### 阶段 E：herdr-core

1. 按 [herdr.dev/core](https://herdr.dev/core/) 安装 herdr-core（`hc`）；以 `agent` 用户运行。
2. 启动常驻会话：`hc run --bg --name codex codex`、`hc run --bg --name pi pi`（工作目录放 `~/work`）。
3. 验收：`hc ls` 能看到两个终端；`hc read`/`hc attach` 正常；关闭 SSH 后会话仍在；配置 systemd user service 保证开机自启（或 `hc` 自带守护）。
4. 注意：Alma 与 Herdr 手机 App 连接的是 **herdr-core**（新架构），不是旧版 Herdr TUI 的独立 server。

### 阶段 F：Alma Server + Alma Android

1. 下载 `alma-server-<ver>-linux-x64.tar.gz` 解压到 `/opt/alma-server`；`alma-server --version`。
2. systemd user service（`~/.config/systemd/user/alma-server.service`，`User=agent`，`Environment=ALMA_TOOL_APPROVAL=ask`），`systemctl --user enable --now alma-server`；`sudo loginctl enable-linger agent`。
3. `alma-server status` 确认 `127.0.0.1:23001`；SSH 隧道打开 Web UI 检查 herdr agents 是否出现。
4. 你到 community.alma.now 取 relay token → `alma-server pair --token <token>` → 手机 Alma 扫码；验证：蜂窝网络下看会话、回复、审批、通知；重启 VM 后服务与工作区恢复。
5. Android 安装 Alma APK（GitHub releases）。

### 阶段 G：OpenClash 灰度启用

见第 6 节；在阶段 A 之前或之后均可，但建议在下载 GitHub/npm 资源前先打通，避免国内网络拖慢安装。

### 阶段 H：可选客户端

- **DSH Go**：手机与 VM 均已在 Tailscale；在 App 里添加 VM（Tailscale IP），按提示部署 standalone Agent Host，选 Codex 或 ACP/pi 引擎，验证独立会话。
- **herdr-mobile**：SSH 连 VM 的 herdr-core，验证状态/回复。

---

## 8. 验收清单

| 阶段 | 验收项 |
|---|---|
| A 建 VM | 静态 IP `192.168.1.10` 可达；经 OpenWrt 出网；`onboot` 与 Guest Agent 生效；快照已建 |
| B 账号/网络 | `agent` 无 sudo；SSH 仅密钥且仅 tailnet/LAN 可达；Tailscale 手机↔VM 互通 |
| C magpie | 3425 仅 `127.0.0.1` 监听；停网关→agent 请求失败，起网关→恢复；Web 3430 仅回环 |
| D Agent | Codex 与 pi 各完成一次真实对话/改文件；会话工作目录在 `~/work` |
| E herdr | `hc ls` 两终端常驻；断开客户端不中断；重启 VM 后自动恢复（或明确记录手动恢复步骤） |
| F Alma | 手机蜂窝网络可看/回/审批 herdr 中 Codex 与 pi；推送正常；`ALMA_TOOL_APPROVAL=ask` 生效 |
| G OpenClash | VM 访问 OpenAI/GitHub 成功；主 WiFi 下 R1 LuCI/SSH/PVE 入口不受影响；`fw4 check` 通过 |
| H 暴露面 | 外网（蜂窝）扫描/尝试连接 VM 的 22/23001/3425 均不可达（仅 Relay/Tailscale 路径可用） |
| I 备份 | PVE 备份 + `~/.local/share/alma`、`~/.config/magpie`、`~/.config/herdr`、`~/work`、`~/spaces`、`~/files`、`~/images` 加密备份可恢复 |

---

## 9. 安全、运维与备份

- 权限分层：`ops`（sudo 维护）≠ `agent`（跑 agent，无 sudo）；agent 不持有 PVE root/API 凭据，不挂载宿主机目录。
- 审批：Alma `ALMA_TOOL_APPROVAL=ask`；Codex 保持默认确认；pi 先限定在 `~/work` 验证。
- 凭据：relay token/二维码、magpie Web 链接、gateway key、API Key 不入仓库；放入 `~/.config/magpie`（权限 600）并纳入加密备份。
- 端口：23001/3425/3430 仅回环；22 仅 tailnet/LAN；OpenWrt/光猫不加映射。
- 备份：PVE 定期备份 VM 102（停机或暂停活跃任务后快照）；`~/work`、`~/spaces` 用 git 远程或加密同步；升级 Alma/herdr/magpie/Codex 前留 PVE 快照。
- 更新策略：Alma Server 自动更新（可 `ALMA_AUTO_UPDATE=0` 关闭）；herdr 用 `hc update`；magpie/Codex/pi 手动或固定版本，升级前看 release notes。
- 资源观察：VM 102 初期 4C/8G；若内存紧张可降到 2C/6G（`qm set 102 --cores 2 --memory 6144` 并重启）。

---

## 10. 风险与回滚

| 风险 | 缓解 / 回滚 |
|---|---|
| OpenClash 影响 R1 管理入口 | 只代理 `192.168.1.10`；绕过 `192.168.1.2` 与 `192.168.18.0/24`；异常时 `openclash stop` 即恢复直连；VM 101 快照兜底 |
| OpenClash DNS 与 https-dns-proxy 冲突 | fake-ip 由 OpenClash 接管，保留国内 DNS fallback；验证 nslookup/解析后放行 |
| Alma Relay 不可用或隐私顾虑 | 备选 Tailscale 直连（需 Alma Server 支持或 SSH 隧道 Web UI）；可自建 relay（官方支持 Docker/Workers） |
| magpie 订阅登录回调失败 | 用 SSH 转发 1455 或复制回调地址回填；或 `magpie accounts discovery off` 全部手工配置 |
| 两个客户端同时操作同一会话 | Alma 为主，DSH Go/herdr-mobile 只开独立会话 |
| VM 磁盘/内存不足 | 150G thin 实际占用小（Muse 同规格仅用 1.1G）；`qm resize` 可扩；`local-lvm` 余量 365G |
| Agent 误操作 | `agent` 无 sudo、工作区隔离、审批开启、重要仓库先提交再让 agent 改 |

---

## 11. 需要你提供 / 确认的输入

1. **OpenClash 订阅**：C52D 上正在用的订阅链接或 `config.yaml`（或授权我从 C52D 导出）——启用 R1 OpenClash 必需。
2. **Alma Relay token**：你在 [community.alma.now/connect-desktop](https://community.alma.now/connect-desktop) 登录后获取（配对时用，不需要发给我，直接在 VM 上执行或我生成二维码你扫）。
3. **Tailscale 登录**：`tailscale up` 会打印授权链接，需要你浏览器点一下。
4. **magpie 凭据**：ChatGPT/Copilot 订阅与各家 API Key 由你本人在 magpie 里填写（我不接触明文）。
5. 是否同意 VM 规格用 **4 vCPU / 8 GB / 150 GB**（与 Muse 快照对齐；若想保守可改 2 vCPU / 6 GB / 60 GB）。

确认后即可从「阶段 A（建 VM 102）」开始执行；OpenClash 与 Tailscale 的交互步骤我会在需要你扫码/授权时停下来提示。

---

## 12. 实际部署记录（2026-12-17，执行结果）

> 状态：**基础环境与软件栈已全部落地**；剩余仅需你本人完成的授权/登录（Tailscale、magpie 凭据、Alma relay 配对、Codex 设备码登录）。

### 12.1 VM 102（ai-agent）

- PVE 配置：`q35` + OVMF，4 vCPU（host）/ 8192 MB（balloon=0），`local-lvm` 150G（virtio-scsi-single，discard/iothread/ssd），`net0` virtio→vmbr0（`BC:24:11:54:91:D2`），`onboot=1`，Guest Agent 启用；静态 `192.168.1.10/24`，网关/DNS `192.168.1.1`。
- 系统：Ubuntu 24.04.5 LTS（内核 6.8.0-155-generic），时区 Asia/Shanghai，apt 源中科大；磁盘 145G 已用约 5G，内存空闲约 6.9G。
- 用户：`ops`（uid 1000，NOPASSWD sudo，SSH 维护）；`agent`（uid 1001，无 sudo，运行全部 agent 服务，linger=yes）。SSH 仅 ed25519 公钥（`keys/ai-vm-key`），`PermitRootLogin no`、`PasswordAuthentication no`；ufw 默认拒绝入站，仅放行 `192.168.1.0/24` 与 `tailscale0` 的 22/tcp。
- 已装：qemu-guest-agent、git 2.43、curl、jq 1.7、ripgrep、tmux、htop、ufw、build-essential（gcc 13.3）、Python 3.12.3、ffmpeg 6.1.1、sqlite3 3.45.1、Node.js v24.24.0 / npm 11.21.3、uv 0.13.17。
- 快照：`qm snapshot 102 base-20261217`（2026-12-17 12:50，含全部软件栈，未含用户凭据）。
- 目录：`/home/agent/{work,spaces,data/browser,data/agents,files,images}`。

### 12.2 R1 OpenClash（灰度启用）

- 配置：`config_path=/etc/openclash/config/sub.yaml`（从 C52D 复制其正在用的订阅，已保存副本 `re-cp-02-flash-kit/r1/oc/sub.yaml`，敏感）；`en_mode=redir-host`；`lan_ac_mode=1` + `lan_ac_white_ips=192.168.1.10`（**必须用 `uci add_list`，写成列表**）；`router_self_proxy=0`；UDP 代理开、QUIC 禁用；`update=0`；`enable=1`；OpenClash http 认证开启。
- 实测：VM 102 出网 IP `<PROXY_EXIT_IP>`；`api.openai.com` 返回 401（可达），GitHub/百度正常；主 WiFi 下 LuCI `192.168.18.165`、PVE 8006、PVE 内 DNS 均不受影响。
- 备份：R1 `/root/openclash.config.bak.20261217`；回滚 `openclash stop` 即恢复直连（仅影响 VM 102 出网）。

### 12.3 VM 102 软件栈与运行状态

| 组件 | 版本 / 路径 | 运行方式 |
|---|---|---|
| Codex CLI | `codex-cli 0.178.0`（`/usr/bin/codex`） | herdr 工作区 `work` 中按需启动；**待设备码登录** |
| pi | `@earendil-works/pi-coding-agent 1.10.0`（`/usr/bin/pi`） | 已作为 herdr 会话 `hc:t6` 常驻（idle） |
| herdr-core | `0.1.23`（`/home/agent/.local/bin/{herdr-core,hc}`） | `systemd --user` `herdr-core.service`，socket `/run/user/1001/herdr-core/default.sock` |
| magpie | `0.1.6649`（`/home/agent/.local/bin/magpie`） | `systemd --user` `magpie.service`：网关 `127.0.0.1:3425`、Web `127.0.0.1:3430`（`MAGPIE_WEB_KEY` 存 `~/.config/magpie-web.env`，600） |
| Alma Server | `0.4.2798`（`/opt/alma-server`，`/usr/local/bin/alma-server`） | `systemd --user` `alma-server.service`，`ALMA_TOOL_APPROVAL=ask`，监听 `127.0.0.1:23001`；Relay 未配对 |
| Tailscale | `1.106.6` | 已装未登录（需浏览器授权） |

- 三个 user 服务均 `enabled` + `active`，`agent` 已开 linger，重启后自动拉起。
- herdr 工作区：`alma herdr workspaces` → `work`（`~/work`），含 pi 会话 1 个（free）；Codex 登录后可用 `alma herdr new --workspace work --agent codex --title "Codex"` 加入。
- magpie 网关当前 `/v1/models` 为空（等待在 Web UI 里填 ChatGPT/Copilot 订阅与 API Key），填好后用 `magpie codex <provider/model>` / `magpie pi <provider/model>` 接入。

### 12.4 你还需要做的 4 件事

1. **Tailscale 授权**：浏览器打开 `<TAILSCALE_LOGIN_LINK>`（若过期，我重跑 `sudo tailscale up --hostname=ai-agent` 出新链接）；授权后在手机装 Tailscale 并登录同一账号。
2. **magpie 凭据**：通过 SSH 隧道打开 magpie Web（见 12.5），在其中填 ChatGPT/Copilot 订阅与各家 API Key；我不接触明文。
3. **Alma 配对**：到 [community.alma.now/connect-desktop](https://community.alma.now/connect-desktop) 登录复制 relay token 发我（或自行在 VM 执行 `alma-server pair --token <token>`），我执行后把二维码/配对码给你，用 Android Alma 扫码。
4. **Codex 登录**：在 herdr 终端 `codex-login`（或 Alma 里的 Codex 会话）选择「Sign in with Device Code」，打开 `https://auth.openai.com/codex/device` 输入一次性码（约 15 分钟有效，过期按 `esc` 重来）。

### 12.5 管理入口与 SSH 隧道

- 经 PVE 跳板到 VM 102（需 `keys/ai-vm-key`）：
  - `ssh -i keys/ai-vm-key -J root@192.168.18.165:2222 ops@192.168.1.10`
  - magpie Web：`ssh -i keys/ai-vm-key -N -L 3430:127.0.0.1:3430 -J root@192.168.18.165:2222 ops@192.168.1.10`，然后浏览器开 `http://127.0.0.1:3430/?k=<MAGPIE_WEB_KEY>`（key 见 VM 上 `/home/agent/.config/magpie-web.env`，不要外传）。
  - Alma Web UI：`ssh -i keys/ai-vm-key -N -L 23001:127.0.0.1:23001 -J root@192.168.18.165:2222 ops@192.168.1.10`，开 `http://127.0.0.1:23001`。
- Tailscale 登录后：`ssh -i keys/ai-vm-key ops@<VM_Tailscale_IP>`，可直达 22 与端口转发。
- 脚本：`re-cp-02-flash-kit/r1/vm102.py`（stdin 传命令，经 PVE 跳板以 `ops` 执行）。
