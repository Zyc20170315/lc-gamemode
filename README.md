# LiveContainer + SideStore 二合一 · 内置 Game Mode（解锁 ~7.5GB 内存）

针对 <https://github.com/LiveContainer/LiveContainer> 官方构建做的**最小改动版**：
二合一（自带 SideStore）不变，只是把 Game Mode 标记直接写进 Info.plist。

- 不用再「设置 → 多个 LiveContainer → 允许 Game Mode → 再装一个 LC2」
- 不多占签名槽位（还是 1 个）
- 打开 App 即进入 Game Mode，guest app 可用内存从 **~6GB** 提到 **~7.5GB**（8GB 机型）

## 为什么原来只有 6GB

LiveContainer 的 entitlements 里本来就有
`com.apple.developer.kernel.increased-memory-limit`（我已在官方 IPA 主可执行文件的
内嵌 entitlements 里逐字节确认），但 iOS 只给 **Game Mode 应用**开放到接近满血的额度。

维护者 khanhduytran0 在 [#1656](https://github.com/LiveContainer/LiveContainer/issues/1656) 的答复：

> 8GB requires Game Mode. It was disabled by default because people kept complaining
> about the annoying banner and issues with it.
> You can add `GCSupportsGameMode` to Info.plist or install another LiveContainer with game mode enabled.

而 `GCSupportsGameMode` 只在**安装时**读取，运行中无法用开关切换（贡献者 SAOMDVN 同上 issue），
所以官方把它做成了「再装一个 LC2」的方案 —— 那正是你想避开的那步。

## 文件清单

| 文件 | 说明 | sha256 |
|---|---|---|
| `LiveContainer+SideStore_3.8.14_GameMode.ipa` | **首选**。nightly（2026‑11‑27 构建，3.8.14），当前对 iOS 27 适配最好，22.9 MB | `9739619cc3fcfc32333c5f55936675736f95a2b87859189666d5dd4d12b50c8c` |
| `LiveContainer+SideStore_3.8.0_GameMode.ipa` | 备选。稳定版 3.8.0（官方标注已过时），33.8 MB | `fbf2b66e272bf5cc73f27f644de85dd6834ddcc9aa10c9c71ca3b36308d919e2` |
| `LiveContainer_3.8.14_GameMode.ipa` | 附赠：只有 LC 本体（不含 SideStore），4.8 MB | `d2a4b240ad18702b8250fb8687ef005b99bf2b58ccf764f417450a41653331f6` |
| `install.py` | **一行引导**（a-Shell 里粘贴即可，无 heredoc） | — |
| `install.sh` | 备用的一键拉取（三源回退，适合存成文件后 `sh install.sh`） | — |
| `update.py` | **一条命令更新**：下载 → 打补丁 → 校验 → 命名（本机/a-Shell/macOS 通用） | — |
| `patch_lc_gamemode.py` | 只打补丁（可作为库 import：`patch_ipa()`） | — |
| `verify_deliverables.py` | 独立验收（逐条比对字节、键、entitlements） | — |
| `.cache/` | 官方原始 IPA 缓存（隐藏目录，别装它，只有 ~6GB） | — |

## 改了什么（只有这些）

| 项目 | 官方包 | 本包 |
|---|---|---|
| `Payload/LiveContainer.app/Info.plist` → `GCSupportsGameMode` | 无 | `true` |
| 同上 → `LSSupportsGameMode` | 无 | `true` |
| 其余 374 / 409 个条目（含主可执行文件、Frameworks、SideStore、`_CodeSignature`） | — | **逐字节未动** |
| `LSApplicationCategoryType` | `public.app-category.education` | 不变（不想让系统把它当游戏分类） |
| 内嵌 entitlements（`increased-memory-limit`、HealthKit 等） | 有 | 不变 |

验收脚本的检查项全部通过：zip 完整、条目顺序/权限位/时间戳一致、只有主 Info.plist 变化、
只新增 2 个键、主可执行文件字节未变、SideStore 仍在 Frameworks 里（确认还是二合一）。

## 安装

> Game Mode 需要 **iOS 18+**（你的设备是 iOS 27，没问题）。
> 本包未签名，安装器会用它自己的证书重签；Info.plist 会原样保留。

**路径 A：电脑端（官方推荐给二合一的方式）**
1. 用 [Impactor](https://github.com/khcrysalis/Impactor) 或 [iloader](https://github.com/nab138/iloader)。
2. 登录 Apple ID，拖入 `LiveContainer+SideStore_3.8.14_GameMode.ipa`。
3. 「Only Register Main Bundle」保持勾选 → Install。
4. 设置 → 通用 → VPN 与设备管理 → 信任该开发者。

**路径 B：已有独立的 SideStore**
1. SideStore → 右上「＋」→ 选择本 IPA 文件安装。

**覆盖安装（重要）**
- 之前装过官方二合一：**直接覆盖安装**（bundle id 相同）。
- **不要先卸载**：卸载会连带清掉 App Group（`group.com.SideStore.SideStore`）里
  所有已装的 guest app 和数据；覆盖安装不会。
- 装完第一次打开若提示需要重启/刷新，按提示走一遍即可。

## 怎么确认生效

1. 打开 LiveContainer 时，屏幕顶部应出现 **Game Mode** 的系统提示（这就是维护者嫌烦的那个横幅）。
2. 用 MeloNX / RamBench 之类看可用内存：应从 ~6GB 变成 ~7.5GB（8GB 机型）。
3. 想确认包本身：`python3 update.py --check 你装的那个.ipa` —— 打印 `✅ 这个包可以装` 就对了；
   打印 `❌ 这是原始包` 说明装错了（见下面「装了还是 6 GB？」）。

## 回退

装回官方原版即可，同样是覆盖安装：

- `.cache/LiveContainer+SideStore_nightly.ipa`（官方 nightly）
- `.cache/LiveContainer+SideStore_stable.ipa`（官方 `releases/latest`，当前 3.8.0）

## 装了还是 6 GB？（排错三步）

1. `python3 update.py --check 你装的那个.ipa` —— 先确认装的是 `*_GameMode.ipa` 而不是 `.cache/` 里的原始包；
2. SideStore 里关掉 LiveContainer 的自动更新（否则会被官方包顶回 ~6 GB）；
3. 装完杀掉 LiveContainer 再开，必要时重启一次（Game Mode 标志在安装时登记）。

## 已知限制 / 代价

1. **Game Mode 是常开的**，无法在 App 内关掉；嫌横幅烦就装回原版。
2. Game Mode 会让系统降低后台活动，SideStore 的后台刷新若受影响，属正常现象。
3. 每次官方更新后需要重打（见下）；签名槽位仍只占 1 个。
4. 本包只改了 Info.plist，没有改任何代码；如果哪天官方在 CI 里自己加上这个键，
   直接用官方包即可，本仓库就退休了。
5. 不要在已安装的本包上再「打包成 LC2」，LC2 的 Game Mode 取决于它自己的 Info.plist。

## 以后官方更新了，怎么做（四种姿势）

### 姿势 A：丢给我（0 操作）

把这句话发我即可：

> 更新 lc-gamemode 到最新 nightly（二合一 + Game Mode），跑 `update.py` 然后把新包给我

我跑一遍 `python3 update.py --channel nightly`，把新 IPA 和 sha256 回给你（稳定版就把 nightly 换成 stable）。

### 姿势 B：手机自助（a-Shell，推荐你掌握）

1. App Store 装 [a-Shell](https://apps.apple.com/app/a-shell/id1473805438)：免费，自带**完整 CPython**（你这台是 3.13），标准库齐全，不需要 pip。
2. 二选一：
   - **联网拉（推荐，不碰「文件」App）**：脚本托管在 [`Zyc20170315/lc-gamemode`](https://github.com/Zyc20170315/lc-gamemode)；
   - **本地 zip**：把 `lc-gamemode-tools.zip` 放进「文件 → 我的 iPhone → a-Shell」（看不到该目录就用 `pickFolder`）。
3. 打开 a-Shell，**复制粘贴**这一行（它自己建 `~/Documents/lc-gamemode` 并下载全部脚本）：

```
python3 -c "import urllib.request as r;exec(r.urlopen('https://raw.githubusercontent.com/Zyc20170315/lc-gamemode/main/install.py').read().decode())"
```

然后按它打印的两行执行：

```sh
cd ~/Documents/lc-gamemode
python3 update.py --channel nightly
```

（走本地 zip 的话：`cd ~/Documents && python3 -m zipfile -e lc-gamemode-tools.zip lc-gamemode && cd lc-gamemode` 后再跑最后一行。
⚠️ 别把 `install.sh` 正文粘进 shell——它第 2 行的 heredoc 会把你带进 Python 解释器，之后所有命令都失效。）

4. `mv *.ipa ~/Documents/` 把产物挪出来；SideStore →「＋」→ 从文件选它，覆盖安装。

- a-Shell 里只有 `~/Documents` 可写，它就是「文件」里的 a-Shell 目录；`cd` 不带参数会回到这里。
- 解压用 `python3 -m zipfile`（标准库），不依赖有没有装 unzip。
- 默认每次都重新下载拿最新版；`--use-cache` 才复用 `.cache/` 里的旧包。
- 复核任意 ipa：`python3 update.py --check 某个.ipa`（会告诉你这个包是不是带 Game Mode）。
- 更省事：快捷指令 App 里用 a-Shell 的 `Execute Command` 把上面 `cd` + `python3` 做成一个快捷指令，桌面一键更新。
- 详细分步（含报错对照表）见 [`a-shell-guide.md`](a-shell-guide.md)。

### 姿势 C：电脑自助

```sh
cd lc-gamemode
python3 update.py                       # nightly 二合一
python3 update.py --channel stable      # 稳定版二合一
python3 update.py --variant standalone  # 只要 LC 本体
```

脚本自己会：下载 → 打补丁 → 逐条校验（不一致就删掉产物、退出码 1）→ 命名成 `LiveContainer+SideStore_<版本>_GameMode.ipa`。

### 姿势 D：Fork + GitHub Actions（一劳永逸，需一次配置）

改两处，之后点「Sync fork」就自动产出带 Game Mode 的包：

1. `LiveContainer.xcodeproj/project.pbxproj`：给主 target（LiveContainer）的 Debug/Release 两个 buildSettings 各加

```
INFOPLIST_KEY_GCSupportsGameMode = YES;
INFOPLIST_KEY_LSSupportsGameMode = YES;
```

2. `.github/build_github.sh` 末尾兜底（等价于本仓库的补丁，防止 pbxproj 改动没生效）：

```sh
for plist in "./Payload/LiveContainer.app/Info.plist" "./Payload/LiveContainer.app/PlugIns/LiveProcess.appex/Info.plist"; do
  /usr/libexec/PlistBuddy -c "Add :GCSupportsGameMode bool true" "$plist" 2>/dev/null || \
  /usr/libexec/PlistBuddy -c "Set :GCSupportsGameMode true" "$plist"
done
```

三个已知坑：

- fork 后要在 Actions 页手动点一次「I understand my workflows, go ahead and enable them」；
- 官方 `runs-on: xcode-27` 不一定是公共 runner，跑不起来就改成 `macos-latest` 并调 `setup-xcode` 的版本；
- Actions artifact 要登录网页才能下载；想在手机上用 SideStore 直接更新，可让 `release__nightly` job 把包发到你自己 fork 的 Releases，再把那个 `apps.json` 加进 SideStore 源。

> 这次没有替你执行 D（需要你的 GitHub 账号与开启 Actions）；照上面改即可，要我代做说一声。

### 命令速查

| 想做的事 | 命令 |
|---|---|
| 最新 nightly 二合一 | `python3 update.py` |
| 稳定版二合一 | `python3 update.py --channel stable` |
| 只要 LC 本体 | `python3 update.py --variant standalone` |
| 用已下载的 IPA（离线） | `python3 update.py --input 某.ipa` |
| 复用 `.cache/` 缓存、不联网 | `python3 update.py --use-cache` |
| 检查某个 ipa 是否带 Game Mode | `python3 update.py --check 某个.ipa` |

## 参考

- 仓库：<https://github.com/LiveContainer/LiveContainer>
- 内存限制与 Game Mode：[#1656](https://github.com/LiveContainer/LiveContainer/issues/1656)、[#1559](https://github.com/LiveContainer/LiveContainer/issues/1559)、[#1646](https://github.com/LiveContainer/LiveContainer/issues/1646)
- 游戏模式开关的历史原因：[#871](https://github.com/LiveContainer/LiveContainer/issues/871)
- 安装文档：<https://livecontainer.github.io/docs/installation/lc_sidestore>
