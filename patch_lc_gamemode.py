#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
给 LiveContainer / LiveContainer+SideStore 的 IPA 打上 Game Mode 标记。

原理（见 LiveContainer issue #1656）：
  iOS 只有在一开始安装时看到 Info.plist 里的 GCSupportsGameMode 才会为 App
  开启 Game Mode；开启后 8GB 机型的内存上限才会从 ~6GB 提到 ~7.5GB。
  App 运行时无法动态开关，所以只能改包。

本脚本只改 Info.plist，其余条目（含 _CodeSignature、Frameworks、appex）
逐字节原样复制，保证与官方包结构一致；安装时由 Impactor/iloader/SideStore 重签。

命令行用法:
  python3 patch_lc_gamemode.py 输入.ipa 输出.ipa [--game-category]

作为库使用:
  from patch_lc_gamemode import patch_ipa
  info = patch_ipa("in.ipa", "out.ipa")   # 失败抛 PatchError

选项:
  --game-category  额外把 LSApplicationCategoryType 设为 public.app-category.games
                   （对应 LC 设置里的「设为游戏分类」，一般不需要）
"""

import argparse
import hashlib
import os
import plistlib
import sys
import zipfile

# 必须写入的键值
GAME_MODE_KEYS = {
    "GCSupportsGameMode": True,
    "LSSupportsGameMode": True,
}
GAME_CATEGORY = "public.app-category.games"
MEMORY_ENTITLEMENT = b"com.apple.developer.kernel.increased-memory-limit"
ALLOWED_BUNDLE_IDS = ("com.kdt.livecontainer",)


class PatchError(Exception):
    """打补丁失败（输入不合法、自检不通过等）。"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def find_app_prefix(names):
    apps = sorted({p for p in (n.split("/", 2)[1] for n in names
                              if n.startswith("Payload/") and n.count("/") >= 1)
                   if p})
    if len(apps) != 1:
        raise PatchError("Payload 下应只有一个 .app，实际: %r" % apps)
    if not apps[0].endswith(".app"):
        raise PatchError("Payload 下的条目不是 .app: %r" % apps[0])
    return "Payload/" + apps[0] + "/"


def patch_plist(raw, keys, game_category=False):
    fmt = plistlib.FMT_BINARY if raw[:8] == b"bplist00" else plistlib.FMT_XML
    try:
        info = plistlib.loads(raw)
    except Exception as exc:  # noqa: BLE001
        raise PatchError("无法解析 Info.plist: %s" % exc) from exc
    before = {k: info.get(k) for k in keys}
    info.update({k: True for k in keys})
    if game_category:
        info["LSApplicationCategoryType"] = GAME_CATEGORY
    return plistlib.dumps(info, fmt=fmt, sort_keys=False), before, fmt


def patch_ipa(input_path, output_path, game_category=False):
    """把 input_path 的 IPA 打成带 Game Mode 的 output_path，返回摘要 dict。"""
    if not os.path.isfile(input_path):
        raise PatchError("输入文件不存在: %s" % input_path)
    if os.path.abspath(input_path) == os.path.abspath(output_path):
        raise PatchError("输出不能覆盖输入")

    try:
        src = zipfile.ZipFile(input_path)
    except Exception as exc:  # noqa: BLE001
        raise PatchError("打不开输入 IPA: %s" % exc) from exc

    names = src.namelist()
    app_prefix = find_app_prefix(names)

    main_plist = app_prefix + "Info.plist"
    if main_plist not in names:
        raise PatchError("找不到 %s" % main_plist)

    main_info = plistlib.loads(src.read(main_plist))
    bundle_id = main_info.get("CFBundleIdentifier", "")
    if bundle_id not in ALLOWED_BUNDLE_IDS:
        raise PatchError("Bundle ID 不是 LiveContainer: %r" % bundle_id)

    exe_path = app_prefix + main_info["CFBundleExecutable"]
    if exe_path not in names:
        raise PatchError("找不到主可执行文件 %s" % exe_path)

    # 需要重写的 plist：只有主 App 决定 Game Mode；
    # LiveProcess.appex（多任务模式 guest app 所在进程）官方已带 GCSupportsGameMode，
    # 仅当老版本缺失时补上，不额外塞其他键。
    plan = {main_plist: list(GAME_MODE_KEYS)}
    live_process = app_prefix + "PlugIns/LiveProcess.appex/Info.plist"
    if live_process in names:
        try:
            info = plistlib.loads(src.read(live_process))
        except Exception:  # noqa: BLE001
            info = {}
        if info.get("GCSupportsGameMode") is not True:
            plan[live_process] = ["GCSupportsGameMode"]

    patched, before, orig = {}, {}, {}
    for t, keys in plan.items():
        orig[t] = src.read(t)
        data, prev, _fmt = patch_plist(
            orig[t], keys, game_category=game_category and t == main_plist)
        patched[t], before[t] = data, prev
    targets = list(plan)
    # 输入已经是目标状态时，不产生任何字节变化（脚本可安全重复执行）
    expected_changed = {t for t in targets if patched[t] != orig[t]}

    # 写新包：条目顺序、时间戳、权限位、压缩方式全部沿用原始 ZipInfo
    with zipfile.ZipFile(output_path, "w") as dst:
        for info in src.infolist():
            data = patched.get(info.filename)
            if data is None:
                data = src.read(info.filename)
            dst.writestr(info, data, compress_type=info.compress_type)
    src.close()

    try:
        _self_check(input_path, output_path, names, main_plist, main_info,
                    exe_path, targets, expected_changed, game_category)
    except PatchError:
        try:
            os.remove(output_path)
        except OSError:
            pass
        raise

    with open(output_path, "rb") as fh:
        digest = sha(fh.read())

    return {
        "path": output_path,
        "version": main_info.get("CFBundleShortVersionString"),
        "build": main_info.get("CFBundleVersion"),
        "bundle_id": bundle_id,
        "size_mb": os.path.getsize(output_path) / 1048576.0,
        "entries": len(names),
        "targets": targets,
        "changed": sorted(expected_changed),
        "before": before,
        "plan": plan,
        "sha256": digest,
    }


def _self_check(input_path, output_path, names, main_plist, main_info,
                exe_path, targets, expected_changed, game_category):
    problems = []
    out = zipfile.ZipFile(output_path)

    if out.testzip() is not None:
        problems.append("zip 完整性校验失败")

    out_names = out.namelist()
    if out_names != names:
        problems.append("条目列表/顺序与被补丁包不一致")

    # 逐条对比：只有 targets 允许变化
    changed = set()
    with zipfile.ZipFile(input_path) as ref:
        for n in names:
            if n.endswith("/"):
                continue
            if sha(ref.read(n)) != sha(out.read(n)):
                changed.add(n)
    if changed != expected_changed:
        problems.append("改动条目不符合预期: %r" % sorted(changed))

    # 主 plist 键值
    info = plistlib.loads(out.read(main_plist))
    for k in GAME_MODE_KEYS:
        if info.get(k) is not True:
            problems.append("主 Info.plist 缺少 %s=True" % k)
    if not game_category:
        if info.get("LSApplicationCategoryType") != main_info.get("LSApplicationCategoryType"):
            problems.append("LSApplicationCategoryType 被意外改动")

    # 内嵌 entitlements 仍在
    if MEMORY_ENTITLEMENT not in out.read(exe_path):
        problems.append("主可执行文件内嵌 entitlements 丢失 increased-memory-limit")

    # appex plist 仍可解析
    for t in targets:
        try:
            plistlib.loads(out.read(t))
        except Exception as exc:  # noqa: BLE001
            problems.append("%s 无法解析: %s" % (t, exc))

    out.close()

    if problems:
        raise PatchError("自检失败:\n" + "\n".join("  - " + p for p in problems))


def format_report(info):
    lines = ["OK  %s" % info["path"],
             "    版本: %s (%s)" % (info["version"], info["build"]),
             "    大小: %.1f MB   条目: %d   仅改动: %d 个 plist"
             % (info["size_mb"], info["entries"], len(info["changed"]))]
    for t in info["targets"]:
        prev = info["before"][t]
        detail = ", ".join("%s: %r -> True" % (k, prev[k]) for k in info["plan"][t])
        lines.append("    - %s\n        %s" % (t, detail))
    lines.append("    sha256: %s" % info["sha256"])
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--game-category", action="store_true")
    args = ap.parse_args()

    try:
        info = patch_ipa(args.input, args.output, game_category=args.game_category)
    except PatchError as exc:
        print("错误: %s" % exc, file=sys.stderr)
        sys.exit(1)

    print(format_report(info))


if __name__ == "__main__":
    main()
