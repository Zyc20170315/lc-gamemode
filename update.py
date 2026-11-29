#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一条命令更新「Game Mode 版 LiveContainer」：
  下载官方 IPA → 打补丁（加 GCSupportsGameMode）→ 独立校验 → 输出可安装的 IPA

用法:
  python3 update.py                          # nightly 二合一（默认）
  python3 update.py --channel stable         # 稳定版二合一
  python3 update.py --variant standalone     # 只要 LiveContainer 本体
  python3 update.py --input 已下载.ipa       # 离线：用本地文件，不联网
  python3 update.py --check 某个.ipa         # 只检查：这个包能不能给出 8GB
  python3 update.py --use-cache              # 复用 .cache/ 里上次下载的包

可在本机、macOS/Linux、iOS 上的 a-Shell（自带 python3）里直接跑，
只依赖 Python 标准库。
"""

import argparse
import glob
import hashlib
import os
import plistlib
import sys
import time
import urllib.error
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from patch_lc_gamemode import (  # noqa: E402
    GAME_MODE_KEYS, MEMORY_ENTITLEMENT, PatchError, find_app_prefix, patch_ipa,
)
from verify_deliverables import verify_pair  # noqa: E402

RELEASE = "https://github.com/LiveContainer/LiveContainer/releases"
URLS = {
    ("nightly", "combined"): RELEASE + "/download/nightly/LiveContainer+SideStore.ipa",
    ("stable", "combined"): RELEASE + "/latest/download/LiveContainer+SideStore.ipa",
    ("nightly", "standalone"): RELEASE + "/download/nightly/LiveContainer.ipa",
    ("stable", "standalone"): RELEASE + "/latest/download/LiveContainer.ipa",
}
NAMES = {"combined": "LiveContainer+SideStore", "standalone": "LiveContainer"}
UA = {"User-Agent": "Mozilla/5.0 (compatible; lc-gamemode/1.0)"}

# 原始包缓存放在隐藏目录，避免和"要安装的包"混在一起被误装
CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")


def log(msg):
    print(msg, flush=True)


def die(msg):
    print("错误: " + msg, file=sys.stderr)
    sys.exit(1)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def download(url, dest, retries=3):
    """下载到 dest（先写 .part，校验 zip 后再改名）。"""
    part = dest + ".part"
    last = None
    for attempt in range(1, retries + 1):
        try:
            t0 = time.time()
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=180) as resp, open(part, "wb") as fh:
                total = int(resp.headers.get("Content-Length") or 0)
                got = 0
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    fh.write(chunk)
                    got += len(chunk)
            if total and got != total:
                raise IOError("大小不符: 期望 %d，实际 %d" % (total, got))
            with zipfile.ZipFile(part) as z:
                if z.testzip() is not None:
                    raise IOError("下载内容不是完整 zip")
            os.replace(part, dest)
            log("    下载完成 %.1f MB / %.1fs" % (got / 1048576.0, time.time() - t0))
            return dest
        except Exception as exc:  # noqa: BLE001
            last = exc
            try:
                os.remove(part)
            except OSError:
                pass
            if attempt < retries:
                log("    下载失败(%s)，第 %d 次重试…" % (exc, attempt))
                time.sleep(2 * attempt)
    raise IOError("下载失败: %s" % last)


def read_meta(ipa_path):
    try:
        with zipfile.ZipFile(ipa_path) as z:
            prefix = find_app_prefix(z.namelist())
            info = plistlib.loads(z.read(prefix + "Info.plist"))
            exe = z.read(prefix + info["CFBundleExecutable"])
            return info, exe
    except PatchError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise PatchError("不是有效的 IPA/zip: %s (%s)" % (ipa_path, exc)) from exc


def inspect(path):
    """--check：判断一个 IPA 是否带 Game Mode。"""
    if not os.path.isfile(path):
        die("文件不存在: %s" % path)
    try:
        info, exe = read_meta(path)
    except PatchError as exc:
        die(str(exc))

    gc = info.get("GCSupportsGameMode") is True
    ls = info.get("LSSupportsGameMode") is True
    ent = MEMORY_ENTITLEMENT in exe
    size_mb = os.path.getsize(path) / 1048576.0
    with open(path, "rb") as fh:
        digest = sha(fh.read())

    log("文件:   %s" % os.path.abspath(path))
    log("版本:   %s (%s)   %.1f MB" % (info.get("CFBundleShortVersionString"),
                                     info.get("CFBundleVersion"), size_mb))
    log("sha256: %s" % digest)
    log("GCSupportsGameMode: %s" % gc)
    log("LSSupportsGameMode: %s" % ls)
    log("内嵌 increased-memory-limit: %s" % ent)

    if gc and ls:
        log("")
        log("✅ 这个包可以装：装完应显示 ~7.9 GB 可用内存")
    else:
        log("")
        log("❌ 这是原始包（没有 Game Mode 键）：装它只有 ~6 GB")
        log("   要装的是 update.py 生成的那个 *_GameMode.ipa。")
    return 0 if (gc and ls) else 3


def cleanup_old_outputs(out_dir, keep):
    for old in glob.glob(os.path.join(out_dir, "*_GameMode.ipa")):
        if os.path.abspath(old) != os.path.abspath(keep):
            try:
                os.remove(old)
                log("  已清理旧产物: %s" % os.path.basename(old))
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--channel", choices=("nightly", "stable"), default="nightly")
    ap.add_argument("--variant", choices=("combined", "standalone"), default="combined")
    ap.add_argument("--input", help="本地 IPA 路径（给了就不联网）")
    ap.add_argument("--check", metavar="IPA", help="只检查某个 IPA 是否带 Game Mode")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--game-category", action="store_true",
                    help="同时把分类设为游戏（一般不需要）")
    ap.add_argument("--use-cache", action="store_true",
                    help="复用 .cache/ 里已下载的 IPA，不联网")
    args = ap.parse_args()

    if args.check:
        return inspect(args.check)

    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)

    if args.input:
        src_path = args.input
        if not os.path.isfile(src_path):
            die("--input 文件不存在: %s" % src_path)
        log("源: %s（本地）" % src_path)
    else:
        src_path = os.path.join(CACHE_DIR, "%s_%s.ipa" % (NAMES[args.variant], args.channel))
        if args.use_cache:
            if not os.path.isfile(src_path):
                die("--use-cache 但 %s 不存在，先不带该参数跑一次下载。" % src_path)
            log("源: 使用缓存 %s" % src_path)
        else:
            url = URLS[(args.channel, args.variant)]
            log("源: %s" % url)
            try:
                download(url, src_path)
            except IOError as exc:
                die("%s\n  可先在浏览器里下载好，再用 --input 指定本地文件。\n"
                    "  下载地址: %s" % (exc, URLS[(args.channel, args.variant)]))

    try:
        meta, _ = read_meta(src_path)
    except PatchError as exc:
        die(str(exc))

    version = meta.get("CFBundleShortVersionString") or "unknown"
    out_name = "%s_%s_GameMode.ipa" % (NAMES[args.variant], version)
    out_path = os.path.join(args.out_dir, out_name)

    log("处理: %s -> %s" % (os.path.basename(src_path), out_name))
    try:
        info = patch_ipa(src_path, out_path, game_category=args.game_category)
    except PatchError as exc:
        die("打补丁失败: %s" % exc)

    problems = verify_pair(src_path, out_path,
                           expect_side_store=(args.variant == "combined"))
    if problems:
        die("校验未通过，已删除产物:\n" + "\n".join("  - " + p for p in problems))

    cleanup_old_outputs(args.out_dir, keep=out_path)

    abs_out = os.path.abspath(out_path)
    log("")
    log("=" * 56)
    log("要安装的文件（就这一个）：")
    log("  %s" % abs_out)
    log("  版本 %s (%s) · %.1f MB" % (info["version"], info["build"], info["size_mb"]))
    log("  游戏模式键: GCSupportsGameMode=True  LSSupportsGameMode=True")
    log("  sha256 %s" % info["sha256"])
    log("=" * 56)
    log("")
    log("注意：")
    log("  · 装这个文件，别装 .cache/ 里的原始包（那个只有 ~6GB）")
    log("  · SideStore 里关掉 LiveContainer 的自动更新，否则会被官方包顶回去")
    log("  · 装完先杀掉 LiveContainer 再打开（必要时重启一次）")
    log("  · 想复核任意 ipa: python3 update.py --check 某个.ipa")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n已取消", file=sys.stderr)
        sys.exit(130)
