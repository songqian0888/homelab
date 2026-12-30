# 小米电视 EA75 2022款去广告与桌面守护记录

> 日期：2026-12-29 至 2026-12-30 · 设备：小米电视 EA75 2022款（MiTV-ASTP0，Android 9，MIUI TV，1.5G+8G，界面 1080p 输出）
> 操作方式：ai-agent（VM 102）经局域网 ADB 连接电视执行；全程可逆，未卸载系统应用。

## 背景

- 参考了 Gathin23/cleanyourtv 等项目的原理：利用 Android TV 自带 ADB 调试桥，免 root 用 `pm disable-user` 禁用厂商广告/遥测/预装应用（禁用不是卸载，应用仍在系统分区，一条命令可恢复），再换干净桌面。
- 国内版小米是 MIUI TV 桌面（`com.mitv.tvhome`），与海外 Android TV 清单不同，需先只读摸底再动手。
- 摸底发现电视此前已折腾过：原厂桌面与系统设置已禁用，第三方启动器 aslauncher 为默认桌面，Emby/Jellyfin/Kodi/TVBox/网易爆米花/Clash/B站第三方客户端等已安装；`/data` 92% 已用、仅剩 371MB。

## 已做改动（2026-12-29）

### 1. 禁用 5 个小米广告/统计包

均为 `pm disable-user`，未卸载：

| 包 | 作用 |
|---|---|
| tvpushservice | 广告推送服务 |
| miui.analytics / miui.tv.analytics | 数据统计上报 |
| xiaomi.statistic | 统计 |
| mitv.tvmanager | 电视管家（清理弹窗、推荐） |

恢复脚本：ai-agent `~/tv-cleanup/restore.sh`，一条命令还原。

### 2. 安装 Aerial 桌面，解决待机守不住桌面

- 问题：用 LM Ultimate 把默认桌面设为 aslauncher 后，小米待机强停第三方 App，唤醒后官方桌面冒回来。aslauncher 是普通启动器，没有守护机制。
- Aerial（aerial.qust.me）针对国产电视：无障碍 Home Guard 盯前台窗口、通知监听在被强停后由系统拉起复活、`WRITE_SECURE_SETTINGS` 保守护自身；不 root、不停用系统应用。
- 验收：Home Guard 运行中，远程 HOME 键前台为 Aerial，屏保已换成 Aerial 的，ADB 调试被电视关闭时它可自动重新打开。
- 待观察：待机再唤醒后桌面是否仍是 Aerial（测试几天，核心验收项）。aslauncher 保留，随时可切回。
- Aerial 航拍缓存有硬上限（最多 3GB 且不超过剩余空间 1/4），无手动调大小设置；想再省可换静态壁纸/照片屏保。

### 3. 清理存储

- 原厂桌面 `com.mitv.tvhome` 虽已禁用，残留数据仍占 767MB，为全机最大占用。
- 清数据（不卸载、禁用状态不变）后，剩余空间 387MB → 1.0GB（92% → 76%）。
- 下一个大占用：Kodi 数据约 323MB，暂未动。

## 影音播放器现状

- 已安装 VidHub 与网易爆米花。爆米花国内云盘直连全（百度/115/阿里/天翼/123 等）且支持 Emby/Jellyfin；VidHub 多 Google Drive/OneDrive/Dropbox，也支持 Emby/Jellyfin/Plex。两者互补。
- 暂无本地片源、从零开始；Jellyfin 私人影音服务器方案已评估（装 ai-agent、直通播放为主），存储与片源未定，暂未安装。先测云盘直连手感（起播/拖动、刮削、字幕、断点续播），再决定是否需要 Jellyfin 海报墙层。

## B站第三方客户端现状（2026-12-30 盘点）

电视上装有 3 个：BV（v0.3.0 alpha，主力）、BLBL（v0.1.20）、BiliTV（v0.9.0）。最早用的 BBLL 已不能用并卸载。

- BV 官方仓库 aaa1115910/bv 已停更一年多（最后推送 2025-12-08，正式版停在 v0.2.9）；电视上的 v0.3.0 alpha 为社区 fork 构建，来源需甄别。
- 第三方客户端靠封装官方 API，B站改接口/风控后易集体失效；能播就先用，失效再找当时还活着的 fork 或替代。
- youhunwl/TVAPP 可作电视应用索引，但含大量魔改/解锁版 APK，装前应验签名与权限，优先开源标注。

## 没动的东西

- aslauncher、Emby/Jellyfin/Kodi/TVBox/爆米花/Clash/B站客户端未动；开机广告为固件播放，ADB 禁用去不掉（可打客服关）。

## 接下来观察

- [ ] 待机唤醒后 Aerial 是否守住桌面
- [ ] 重启后开机/桌面是否干净、无广告推送弹窗
- [ ] 云盘直连播放手感（爆米花/VidHub）
- [ ] 存储剩余 1.0GB，电视再卡先看这里
