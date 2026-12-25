#!/usr/bin/env python3
"""把展示页发布到 R1 OpenWrt 的 /www/homelab/。

用法：
    export OWRT_HOST=192.168.18.165 OWRT_PASS='<OPENWRT_ROOT_PASSWORD>'
    python scripts/deploy_site.py

上传内容：index.html、README.md、assets/r1-pro.png（相对本仓库根目录）。
"""
import os
import sys

import paramiko

HOST = os.environ.get("OWRT_HOST", "192.168.18.165")
PORT = int(os.environ.get("OWRT_PORT", "22"))
USER = os.environ.get("OWRT_USER", "root")
PASS = os.environ.get("OWRT_PASS", "")
if not PASS:
    sys.exit("请先设置 OWRT_PASS 环境变量")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = [
    ("index.html", "/www/homelab/index.html"),
    ("README.md", "/www/homelab/README.md"),
    ("assets/r1-pro.png", "/www/homelab/assets/r1-pro.png"),
]

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(HOST, port=PORT, username=USER, password=PASS, timeout=10,
               look_for_keys=False, allow_agent=False)
sftp = client.open_sftp()
for sub in ("/www/homelab", "/www/homelab/assets"):
    try:
        sftp.stat(sub)
    except IOError:
        sftp.mkdir(sub, 0o755)
for src, dst in FILES:
    local = os.path.join(ROOT, src)
    sftp.put(local, dst)
    sftp.chmod(dst, 0o644)
    print("uploaded", src, "->", dst)
sftp.close()
client.close()
