# 在 a-Shell 里自己更新（手机版）

两条路，任选：

- **路线 1（推荐）**：一条命令联网拉，脚本自动落到 `~/Documents/lc-gamemode`。
- **路线 2**：用 `pickFolder` 读本地的 zip（网络不通时用）。

---

## 路线 1：一条命令（不碰「文件」App）

打开 a-Shell，确认提示符是 `[Documents]$`，然后**复制粘贴**这一行：

```
python3 -c "import urllib.request as r;exec(r.urlopen('https://raw.githubusercontent.com/Zyc20170315/lc-gamemode/main/install.py').read().decode())"
```

它会自己建目录、依次下载 5 个文件（`raw` → `jsDelivr` → `ghproxy` 自动换源）。成功时打印：

```
目标目录: /private/var/mobile/.../Documents/lc-gamemode
  已获取 update.py (... B)
  已获取 patch_lc_gamemode.py (... B)
  已获取 verify_deliverables.py (... B)
  已获取 README.md (... B)
  已获取 a-shell-guide.md (... B)

完成。下一步：
  cd .../lc-gamemode
  python3 update.py --channel nightly
```

然后照它最后两行来：

```sh
cd ~/Documents/lc-gamemode
python3 update.py --channel nightly
```

首次下载约 23MB，**别锁屏、别切走**。成功时：

```
========================================================
要安装的文件（就这一个）：
  .../lc-gamemode/LiveContainer+SideStore_3.8.14_GameMode.ipa
  版本 3.8.14 (...) · 22.9 MB
  游戏模式键: GCSupportsGameMode=True  LSSupportsGameMode=True
  sha256 9739619c...
========================================================
```

### 这一行太长、被终端截断了？

分两步，每条都短：

```
python3 -c "import urllib.request as r;open('install.py','wb').write(r.urlopen('https://raw.githubusercontent.com/Zyc20170315/lc-gamemode/main/install.py').read())"
python3 install.py
```

第二条会打印同样的"下一步"。

> ⚠️ 别把 `install.sh` 的**正文**粘进 shell。它不是命令，粘进去会把第 2 行的 heredoc
> 变成 Python 交互解释器（你会看到 `Python 3.x ... Type "help"...`），后面所有命令都会失效。
> 真进了那个状态就按 `Ctrl-D`（或输入 `exit()`）退回 `[Documents]$`。

## 路线 2：用 pickFolder 读本地 zip

```sh
pickFolder                  # 弹出文件选择器：选中 zip 所在的"文件夹"
showmarks                   # 看刚生成的书签名
jump <书签名>                # 进入该目录（也可 cd ~<书签名>）
pwd; ls                     # 确认能看到 lc-gamemode-tools.zip
cp lc-gamemode-tools.zip ~/Documents/
cd ~/Documents
python3 -m zipfile -e lc-gamemode-tools.zip lc-gamemode
cd lc-gamemode
python3 update.py --channel nightly
```

- `pickFolder` 选的是**文件夹**，不是文件；zip 放在 iCloud 云盘任意目录最省事。
- 「文件」里看不到 a-Shell 目录时就走这条（不需要它出现）。

---

## 把产物拿出来装

```sh
mv *.ipa ~/Documents/
```

SideStore → 右上「＋」→ 从文件选择 → 选出新 IPA → **覆盖安装**（别先卸载，会清掉 App Group 里已装的应用和数据）。

## 常用参数

```sh
python3 update.py --channel stable          # 稳定版二合一
python3 update.py --variant standalone      # 只要 LC 本体
python3 update.py --input 已下载.ipa        # 离线，用本地文件
python3 update.py --use-cache               # 复用 .cache/ 里上次下载的包
python3 update.py --check 某个.ipa          # 检查一个 ipa 是否带 Game Mode
```

## 装了还是 6 GB？按顺序查

1. **先确认你装的是哪个文件**（最容易错的一步）：

```sh
python3 update.py --check ~/Documents/LiveContainer+SideStore_3.8.14_GameMode.ipa
```

- 打印 `✅ 这个包可以装` → 包是对的，往下查第 2、3 步；
- 打印 `❌ 这是原始包` → 装错了，装的是 `.cache/` 里那种原始包，换 `*_GameMode.ipa` 重装。

2. **SideStore 里关掉 LiveContainer 的自动更新**：否则它会把官方包（不带 Game Mode）重新装回来，
   内存就回到 ~6 GB。别点「Update All」。

3. **装完先上滑杀掉 LiveContainer 再打开**；还不行就重启一次手机 —— Game Mode 标志是在安装时登记的。

## 常见报错对照

| 现象 | 原因 | 处理 |
|---|---|---|
| `set: command not found` / `BRANCH=... not found` | 把 `install.sh` 正文粘进了 shell | 按 `Ctrl-D` 退出，改用路线 1 的一行命令 |
| 光标前是 `>>>` 或 `>>>>` | 进了 Python 交互模式 | 输入 `exit()` 或按 `Ctrl-D` 回到 `[Documents]$` |
| `python3: command not found` | 不在 a-Shell 里 | 回到 a-Shell，`python3 -V` 看版本 |
| `can't open file '.../update.py'` | 不在 `~/Documents/lc-gamemode` 里 | 先 `cd ~/Documents/lc-gamemode`，或先跑路线 1 下载 |
| 一行命令报 404 / 超时 | raw 源受限 | 把 `raw.githubusercontent.com/Zyc20170315/lc-gamemode/main/` 换成 `cdn.jsdelivr.net/gh/Zyc20170315/lc-gamemode@main/` |
| `File is not a zip file` | 下载不完整 | 重跑；或浏览器下好再用 `--input` |
| `Bundle ID 不是 LiveContainer: ...` | 给错了 IPA | 确认是 LiveContainer / LiveContainer+SideStore |
| 中文显示成方块 | a-Shell 字体不含中文 | 不影响结果，看 `OK` / `sha256` 两行 |
| 装完还是 6 GB | 装错包 / 被 SideStore 更新回去 / 没重启 | 按上面「装了还是 6 GB？」三步查 |

## 可选：做成桌面一键

快捷指令 App → 新建 **Execute Command**（a-Shell 提供）→ 命令填：

```
cd ~/Documents/lc-gamemode && python3 update.py --channel nightly
```

存成「更新 LiveContainer」放主屏，以后点一下即可（会切到 a-Shell 运行，属正常）。

---

脚本原理与源码级改动说明见同目录 `README.md`。
