# How Many Dudes 存档修改器

一个针对游戏 **《How Many Dudes》** 本地存档的桌面修改工具（GUI），基于 Python + PySide6。

支持游戏版本：**v1.0.12-rc.5**　|　界面支持 **中文 / English** 一键切换

## ✨ 功能

- **进行中对局**（`save_data.json`）
  - 编辑回合数
  - 兄弟名单：修改职业 / 昏迷回合 / 数量（数量可增减，自动增删兄弟）
  - 喂食食物：为每种兄弟配置食物（仅可选当前拥有的兄弟类型，每种兄弟一条）
  - 拥有道具（消耗品）：修改类型与数量
- **图鉴解锁**（`global.json`）
  - 显示官方完整图集（职业 / 遗物 / 护身符 共 451 项），未获得项灰色标记
  - 逐项解锁银星 / 金星，或一键批量解锁
  - 难度数据一键同步（把某个难度的解锁数据覆盖到另一难度）
- **成就**（`global.json`）
  - 显示全部成就的名称、描述、进度、完成状态，支持中英文
- **通用**
  - 自动探测存档目录，或手动选择（选择会被记住）
  - 一键打开当前存档位置
  - 每次保存前自动备份（保留最近 20 份），可随时恢复
  - 官方本地化数据，中英文名/描述齐全

## 📥 使用

### 方式一：直接运行（推荐）
下载 `dist/HowManyDudesSaveEditor.exe`（单文件，无需安装 Python），双击运行即可。

### 方式二：源码运行
```bash
pip install -r requirements.txt
python main.py
```

## 🎮 存档位置

默认位于 `%LOCALAPPDATA%\HowManyDudes\<SteamID>\<存档ID>\`，程序会自动探测；
也可通过界面底部「选择存档目录…」手动指定。

> ⚠️ 修改前建议先关闭游戏；程序会在保存前自动备份，但请妥善保管原始存档。

## 📚 文档

- 开发者文档：[`docs/README.md`](docs/README.md)
- 模块说明：[`docs/modules.md`](docs/modules.md)
- 存档格式与数据来源：[`docs/save_format.md`](docs/save_format.md)

## 🔧 打包

```bat
build.bat
```
产物：`dist\HowManyDudesSaveEditor.exe`（详见 [`HowManyDudesSaveEditor.spec`](HowManyDudesSaveEditor.spec)）。

## ⚖️ 免责声明

本工具是社区爱好者开发的开源项目，**非官方工具**，与游戏开发商无关。
修改本地存档可能影响游戏体验或造成数据异常，请**自行承担使用风险**，使用前建议备份。

## 📄 开源协议

本项目基于 [LICENSE](LICENSE) 发布，欢迎查看、使用与参与。
