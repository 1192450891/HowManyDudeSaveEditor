# How Many Dudes 存档修改器 — 开发者文档

> **开源项目**：<https://github.com/1192450891/HowManyDudeSaveEditor>
>
> **免责声明**：本工具为社区开源项目，**非官方工具**，与游戏开发商无关。
> 修改本地存档可能影响游戏体验或造成数据异常，请**自行承担使用风险**；使用前建议备份。

一个针对游戏 **《How Many Dudes》** 本地存档的桌面修改工具（GUI）。

- **目标存档版本**：`v1.0.12-rc.5`
- **技术栈**：Python 3.13 + PySide6（Qt for Python）+ 暗色 Fusion 主题 + PyInstaller（打包）
- **界面语言**：中文 / English 可一键切换（基于游戏官方本地化文件）

## 文档索引

| 文档 | 内容 |
|---|---|
| [`docs/modules.md`](modules.md) | 各模块职责、关键接口、实现要点 |
| [`docs/save_format.md`](save_format.md) | 存档数据结构、数据来源（游戏官方文件） |
| `PLAN.md` | 实现计划与决策记录 |
| `test_core.py` | 数据层自测脚本 |

## 快速开始

```bash
# 安装依赖（系统 Python 3.13 已装 PySide6）
pip install -r requirements.txt

# 启动 GUI
python main.py

# 数据层自测
python test_core.py
```

> 注意：本项目不使用 `.venv`，运行/编辑统一使用系统 Python（已装有 PySide6）。
> 若 VS Code 提示无法解析 PySide6，请确认解释器是系统 Python（见 `.vscode/settings.json` 的 `python.defaultInterpreterPath`）。

## 目录结构

```
.
├── main.py                 # 入口：QApplication、图标、AppUserModelID
├── config.py               # 全局配置：存档路径解析、职业白名单、语言转发
├── translations.py         # 翻译数据（脚本从游戏官方文件生成，勿手改）
├── requirements.txt        # PySide6 / pyinstaller
├── test_core.py            # M1 数据层自测
├── core/
│   ├── save_io.py          # JSON 读写（保持 .0 格式）、原子写回
│   ├── backup.py           # 备份 / 恢复 / 清理
│   ├── models.py           # Dude / Collectible / Achievement 数据类
│   └── validators.py       # 字段合法性校验
├── ui/
│   ├── main_window.py      # 主窗口（4 个页签 + 状态栏按钮）
│   ├── run_page.py         # 进行中对局页（兄弟/消耗品/喂食）
│   ├── collection_page.py  # 图鉴解锁页（完整图集 + 难度同步）
│   ├── achievement_page.py # 成就页
│   ├── info_page.py        # 说明页（带背景图）
│   └── theme.py            # 暗色主题、BgPage、ArrowSpinBox
├── res/                    # Bg.png（背景）/ Icon.png（图标）
└── docs/                   # 本文档
```

## 存档位置

- 默认：`C:\Users\<user>\AppData\Local\HowManyDudes\<steamid>\<saveid>\`
- 三个 JSON 文件：
  - `save_data.json` — 进行中对局
  - `global.json` — 总进度（图鉴 / 成就）
  - `settings.json` — 图形设置（一般不修改）
- 解析优先级：环境变量 `HMD_SAVE_DIR` > 用户手动选择（`%LOCALAPPDATA%\HowManyDudesSaveEditor\save_dir.txt`）> 自动探测
- GUI 底部状态栏提供「打开当前存档位置」「选择存档目录…」按钮

## 测试与验证方式

- **单元/数据层**：`python test_core.py`（可设 `HMD_SAVE_DIR` 指向测试存档）
- **GUI 冒烟测试**：`QT_QPA_PLATFORM=offscreen` 下创建 `MainWindow`，检查各页表格行数与数据
  ```python
  import os
  os.environ["QT_QPA_PLATFORM"] = "offscreen"
  from PySide6.QtWidgets import QApplication
  from ui.main_window import MainWindow
  app = QApplication([])
  win = MainWindow(); win.show(); app.processEvents()
  ```
- **重要**：offscreen 下避免触发 `QMessageBox` 模态框（会阻塞进程并卡住终端）；
  触发路径（如保存失败、校验失败、越界）在测试中应避免或改用非阻塞分支。
- offscreen 平台不创建 QSpinBox 内部按钮（`findChildren` 为空），属正常现象。
