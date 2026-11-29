#!/bin/sh
# lc-gamemode 一键拉取脚本（a-Shell / macOS / Linux，只要有 python3）
#
# 用法:
#   sh install.sh
#
# 在当前目录下载全部脚本；已存在则覆盖（幂等）。
# 依次尝试 jsDelivr / GitHub raw / ghproxy 三个源，任一成功即停。

set -u

REPO="Zyc20170315/lc-gamemode"
BRANCH="main"
REQUIRED="update.py patch_lc_gamemode.py verify_deliverables.py a-shell-guide.md install.sh"
OPTIONAL="README.md"

dl() {
python3 - "$1" "$2" <<'PY'
import sys, urllib.request
url, out = sys.argv[1], sys.argv[2]
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (lc-gamemode)"})
with urllib.request.urlopen(req, timeout=90) as r:
    data = r.read()
if len(data) < 40:
    raise SystemExit("内容过短，可能不是文件")
with open(out, "wb") as f:
    f.write(data)
PY
}

SRC1="https://cdn.jsdelivr.net/gh/$REPO@$BRANCH"
SRC2="https://raw.githubusercontent.com/$REPO/$BRANCH"
SRC3="https://ghproxy.net/https://raw.githubusercontent.com/$REPO/$BRANCH"

fetch_one() {
    f="$1"
    for base in "$SRC1" "$SRC2" "$SRC3"; do
        if dl "$base/$f" "$f.dl" 2>/dev/null && mv "$f.dl" "$f" 2>/dev/null; then
            echo "  已获取 $f"
            return 0
        fi
        rm -f "$f.dl"
    done
    echo "  获取失败 $f"
    return 1
}

fail=0
for f in $REQUIRED; do
    fetch_one "$f" || fail=1
done
for f in $OPTIONAL; do
    fetch_one "$f" >/dev/null 2>&1 || true
done

if [ "$fail" -ne 0 ]; then
    echo ""
    echo "有文件没下成。检查网络后重跑: sh install.sh"
    echo "若一直失败，可在电脑上打开 https://github.com/$REPO 手动下载。"
    exit 1
fi

echo ""
echo "完成。下一步:"
echo "  python3 update.py --channel nightly"
