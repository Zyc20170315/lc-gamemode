# 在 a-Shell 里自己更新（手机版）

两条路，任选：

- **路线 1（推荐，不碰「文件」App）**：脚本托管在 `github.com/Zyc20170315/lc-gamemode`，a-Shell 里直接联网拉。
- **路线 2**：用 `pickFolder` 把本地的 zip 读进 a-Shell。

---

## 路线 1：直接联网拉（三条命令）

打开 a-Shell，逐行粘贴：

```sh
mkdir -p ~/Documents/lc-gamemode && cd ~/Documents/lc-gamemode
python3 -c "import urllib.request as u;u.urlretrieve('https://cdn.jsdelivr.net/gh/Zyc20170315/lc-gamemode@main/install.sh','install.sh')" && sh install.sh
python3 update.py --channel nightly
```

- 第 2 行是"引导"：先取 `install.sh`，再由它逐个下载其余脚本（内部会**依次尝试 jsDelivr → GitHub raw → ghproxy** 三个源）。
- 如果第 2 行报 404 或网络错误，把地址里的 `cdn.jsdelivr.net/gh/Zyc20170315/lc-gamemode@main/`
  换成 `raw.githubusercontent.com/Zyc20170315/lc-gamemode/main/` 再试。
- 全程用 `python3` 下载，不依赖 a-Shell 是否带 `curl`。
- 首次下载约 23MB，**别锁屏、别切走**（a-Shell 切后台会被挂起）。

成功时最后几行：

```
完成：./LiveContainer+SideStore_3.8.14_GameMode.ipa
  版本 3.8.14 (...) · 22.9 MB
  sha256 9739619c...
```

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
python3 update.py --use-cache               # 复用 src/ 里上次下载的包
```

## 常见报错对照

| 现象 | 原因 | 处理 |
|---|---|---|
| `python3: command not found` | 不在 a-Shell 里 | 回到 a-Shell，`python3 -V` 应显示 `Python 3.11.x` |
| 引导那行报 404 / 超时 | jsDelivr 未索引或网络受限 | 换成 `raw.githubusercontent.com` 地址；或重试 |
| `有文件没下成` | 三个源都不通 | 换网络重试；或用路线 2 的 zip |
| `File is not a zip file` | 下载不完整 | 重跑；或浏览器下好再用 `--input` |
| `Bundle ID 不是 LiveContainer: ...` | 给错了 IPA | 确认是 LiveContainer / LiveContainer+SideStore |
| `--use-cache 但 ... 不存在` | 还没下过包 | 去掉 `--use-cache` 先跑一次 |
| 中文显示成方块 | a-Shell 字体不含中文 | 不影响结果，看 `OK` / `sha256` 两行 |

## 可选：做成桌面一键

快捷指令 App → 新建 **Execute Command**（a-Shell 提供）→ 命令填：

```
cd ~/Documents/lc-gamemode && python3 update.py --channel nightly
```

存成「更新 LiveContainer」放主屏，以后点一下即可（会切到 a-Shell 运行，属正常）。

---

脚本原理与源码级改动说明见同目录 `README.md`。
