#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lc-gamemode 引导脚本：一条命令把脚本下载到 ~/Documents/lc-gamemode。

a-Shell 里粘贴这一行（不建议手动输入，用复制）:

  python3 -c "import urllib.request as r;exec(r.urlopen('https://raw.githubusercontent.com/Zyc20170315/lc-gamemode/main/install.py').read().decode())"

为什么用 Python 而不是 sh：手机键盘粘贴多行 heredoc 很容易被拆散，
这一行只有一个命令、没有 heredoc，粘进去就会跑。
"""

import os
import sys
import urllib.request

REPO = "Zyc20170315/lc-gamemode"
BRANCH = "main"
FILES = [
    "update.py",
    "patch_lc_gamemode.py",
    "verify_deliverables.py",
    "README.md",
    "a-shell-guide.md",
]
BASES = [
    "https://raw.githubusercontent.com/%s/%s" % (REPO, BRANCH),
    "https://cdn.jsdelivr.net/gh/%s@%s" % (REPO, BRANCH),
    "https://ghproxy.net/https://raw.githubusercontent.com/%s/%s" % (REPO, BRANCH),
]
# 测试时可用环境变量 LCM_DEST 覆盖
DEST = os.environ.get("LCM_DEST") or os.path.expanduser("~/Documents/lc-gamemode")


def fetch(name):
    last = None
    for base in BASES:
        url = base + "/" + name
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "lc-gamemode"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = resp.read()
            if len(data) < 40:
                raise IOError("内容过短，可能不是文件")
            return data
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise IOError("%s 下载失败: %s" % (name, last))


def main():
    print("目标目录: %s" % DEST)
    os.makedirs(DEST, exist_ok=True)
    os.chdir(DEST)

    ok = True
    for name in FILES:
        try:
            data = fetch(name)
            with open(name, "wb") as f:
                f.write(data)
            print("  已获取 %s (%d B)" % (name, len(data)))
        except Exception as exc:  # noqa: BLE001
            ok = False
            print("  失败 %s: %s" % (name, exc))

    if not ok:
        print("")
        print("有文件没下成。换网络重试，或在电脑上打开 https://github.com/%s 手动下载。" % REPO)
        return 1

    print("")
    print("完成。下一步：")
    print("  cd %s" % DEST)
    print("  python3 update.py --channel nightly")
    return 0


if __name__ == "__main__":
    sys.exit(main())
