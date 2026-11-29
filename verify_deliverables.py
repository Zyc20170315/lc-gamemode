#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立验收脚本：不依赖打补丁脚本的自检，重新逐条核对产物。

用法:
  python3 verify_deliverables.py                  # 校验默认的两对（本仓库交付物）
  python3 verify_deliverables.py 源.ipa 产物.ipa   # 校验指定一对；可给多对
  python3 verify_deliverables.py --no-side-store 源.ipa 产物.ipa   # standalone 包
"""

import hashlib
import plistlib
import sys
import zipfile

DEFAULT_PAIRS = [
    ("src/LiveContainer+SideStore_nightly.ipa",
     "LiveContainer+SideStore_3.8.14_GameMode.ipa"),
    ("src/LiveContainer+SideStore_stable.ipa",
     "LiveContainer+SideStore_3.8.0_GameMode.ipa"),
]
MAIN = "Payload/LiveContainer.app/Info.plist"
ENT = b"com.apple.developer.kernel.increased-memory-limit"


def sha(d):
    return hashlib.sha256(d).hexdigest()


def verify_pair(src_path, out_path, expect_side_store=True):
    """返回问题列表；空列表表示通过。"""
    print("== %s" % out_path)
    fails = []

    def check(cond, msg):
        print(("  ok   " if cond else "  FAIL ") + msg)
        if not cond:
            fails.append(msg)

    s, o = zipfile.ZipFile(src_path), zipfile.ZipFile(out_path)

    check(o.testzip() is None, "zip 完整性")
    check(o.namelist() == s.namelist(), "条目顺序与数量一致 (%d)" % len(s.namelist()))
    check(all(n.startswith("Payload/") for n in o.namelist() if n != "Payload/"),
          "所有条目都在 Payload/ 下")
    check(not any("__MACOSX" in n for n in o.namelist()), "无 __MACOSX 垃圾")

    diff = [n for n in s.namelist()
            if not n.endswith("/") and sha(s.read(n)) != sha(o.read(n))]
    check(diff == [MAIN], "只有主 Info.plist 变化: %r" % diff)

    # 目录项与权限位是否原样保留
    s_meta = [(i.filename, i.external_attr, i.date_time, i.compress_type)
              for i in s.infolist()]
    o_meta = [(i.filename, i.external_attr, i.date_time, i.compress_type)
              for i in o.infolist()]
    check(s_meta == o_meta, "每个条目的权限位/时间戳/压缩方式未变")

    raw = o.read(MAIN)
    check(raw[:5] == b"<?xml", "Info.plist 仍是 XML plist")
    info = plistlib.loads(raw)
    old = plistlib.loads(s.read(MAIN))
    check(info.get("GCSupportsGameMode") is True, "GCSupportsGameMode=True")
    check(info.get("LSSupportsGameMode") is True, "LSSupportsGameMode=True")
    check(info.get("CFBundleIdentifier") == "com.kdt.livecontainer",
          "Bundle ID 未变: com.kdt.livecontainer")
    check(info.get("LSApplicationCategoryType") == old.get("LSApplicationCategoryType"),
          "分类未动: %r" % info.get("LSApplicationCategoryType"))
    check(info.get("CFBundleShortVersionString") == old.get("CFBundleShortVersionString"),
          "版本号未变: %s" % info.get("CFBundleShortVersionString"))
    added = set(info) - set(old)
    check(added in ({"GCSupportsGameMode", "LSSupportsGameMode"}, set()),
          "只新增了 2 个键（或已是目标状态）: %r" % sorted(added))

    exe = "Payload/LiveContainer.app/" + info["CFBundleExecutable"]
    check(exe in o.namelist(), "主可执行文件存在: %s" % exe)
    check(ENT in o.read(exe), "内嵌 entitlements 仍含 increased-memory-limit")
    check("com.apple.developer.healthkit" in o.read(exe).decode("utf-8", "replace"),
          "内嵌 entitlements 仍含 healthkit")
    check(o.read(exe) == s.read(exe), "主可执行文件字节未变")

    if expect_side_store:
        check("Payload/LiveContainer.app/Frameworks/SideStoreApp.framework/SideStore"
              in o.namelist(), "SideStore 内嵌存在（二合一）")
        check(info.get("ALTAppGroups") == ["group.com.SideStore.SideStore"],
              "ALTAppGroups 保留")

    print("  size %.2f MB  sha256 %s"
          % (len(open(out_path, "rb").read()) / 1048576.0,
             sha(open(out_path, "rb").read())))
    return fails


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    expect_side_store = "--no-side-store" not in argv

    if not args:
        pairs = DEFAULT_PAIRS
    elif len(args) % 2 == 0:
        pairs = [(args[i], args[i + 1]) for i in range(0, len(args), 2)]
    else:
        print("用法: verify_deliverables.py [--no-side-store] 源.ipa 产物.ipa ...",
              file=sys.stderr)
        return 2

    fails = []
    for src, out in pairs:
        fails.extend(verify_pair(src, out, expect_side_store=expect_side_store))

    print()
    if fails:
        print("验收失败 %d 项" % len(fails))
        return 1
    print("验收全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
