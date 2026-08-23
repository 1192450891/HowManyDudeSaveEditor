# 模块说明

各模块的职责、关键接口与实现要点。建议按 `main.py → config.py → core/* → ui/*` 顺序阅读。

## main.py — 程序入口

- 创建 `QApplication`，设置应用名、窗口图标（`res/Icon.png`）。
- `_set_app_user_model_id("HMD.SaveEditor")`：Windows 上设置显式 AppUserModelID，
  使任务栏按钮使用应用图标而非 `python.exe` 图标（**必须在创建 QApplication 前调用**）。
- `apply_theme(app)` 应用暗色主题，创建 `MainWindow`。

## config.py — 全局配置

**存档路径解析**（优先级从高到低）：
1. 环境变量 `HMD_SAVE_DIR`（测试用）
2. 用户手动选择并持久化的目录（`%LOCALAPPDATA%\HowManyDudesSaveEditor\save_dir.txt`）
3. `_default_save_dir()` 自动探测

- `_default_save_dir()`：扫描 `LocalAppData\HowManyDudes\<steamid>\`，跳过
  `Backup/Screenshots/Rumpus`，优先选含 `save_data.json` 的槽位目录。
- `SAVE_DIR / SAVE_DATA_FILE / GLOBAL_FILE / SETTINGS_FILE / ALL_SAVE_FILES / BACKUP_ROOT`：
  模块级常量，`set_save_dir(path)` 会在运行时更新它们（页面 `reload()` 后生效）。
- `persist_save_dir(path)`：把用户选择写入持久化文件。
- `DUDE_TYPES`：41 种职业白名单（含 `frankendude`）；`DUDE_TYPE_NAMES`：中文名。
- `dude_type_display()` / `dude_type_from_display()`：职业名显示与还原。
- `set_language()/get_language()` 以及成就/图鉴 display 函数均**转发到 translations.py**。

## translations.py — 翻译数据（勿手改数据）

由脚本从**游戏官方文件**提取生成，包含：

- `LANGUAGE / set_language / get_language`：当前显示语言（`zh` / `en`）。
- 职业英文名：`DUDE_TYPE_NAMES_EN`（45 个）。
- 图鉴名：`COLLECTIBLE_NAMES`（中文）/ `COLLECTIBLE_NAMES_EN`（英文），覆盖**官方完整图集 451 项**。
- 成就：`ACHIEVEMENT_NAMES` / `ACHIEVEMENT_NAMES_EN` / `ACHIEVEMENT_DESCRIPTIONS` / `ACHIEVEMENT_DESCRIPTIONS_EN`（69 项）。
- 完整图集 id 分类：`COLLECTIBLE_DUDE_IDS / RELIC_IDS / TRINKET_IDS / ALL_IDS`，
  `collectible_category(cid)` 返回 0=职业 1=遗物 2=护身符（用于排序/过滤）。
- 食物：`FOOD_IDS / FOOD_NAMES / FOOD_NAMES_EN`（8 种，存档 `type` 存 `"ft_"+id`）。
- 消耗品：`CONSUMABLE_IDS / CONSUMABLE_NAMES / CONSUMABLE_NAMES_EN`（7 种）。
- display 函数（`collectible_display` 等）按当前语言返回名称，未命中时返回原始 id。

> 数据来源与重新生成脚本见 `docs/save_format.md`「数据来源」。

## core/save_io.py — 存档读写

- `SaveIOError`：所有存档读写错误统一抛此异常。
- `load_json(path)`：读 JSON（单行长 JSON 也可解析）。
- `dump_json(data)`：自定义序列化，**保持 float 的 `.0` 形式**（如 `63.0`），
  保留字段顺序与未知字段（绝不重建数据）。
- `save_json_atomic(path, data)`：先写临时文件再 `os.replace`，保证原子写回。
- `round_int(value)`：安全转 int。

## core/backup.py — 备份

- `make_backup(files, tag)`：写回前把存档复制到 `Backup\manual\<tag>_<timestamp>\`，返回备份目录。
- `_prune_backups(keep)`：只保留最近 `config.BACKUP_KEEP_COUNT`（20）份。
- `list_backups()` / `restore_latest(files)`：列出/恢复最近备份。

## core/models.py — 数据模型

轻量封装，`raw` 直接引用原 dict，**改属性即改原存档数据**：

- `Dude(id, raw)`：`type / hp_percent(0~1) / knockout_rounds`。
- `Collectible(id, raw)`：`gold_star / silver_star / best_round / rounds_played`。
- `Achievement(id, raw)`：`progress / complete`。
- 工厂函数：`iter_dudes(data)`、`get_collectibles_by_tier(data)`（返回 `list[dict[str, Collectible]]`）、
  `iter_achievements(data)`。

## core/validators.py — 校验

`validate_*` 系列（week、hp_percent、dude_type、结构校验等），在写回前检查数据合法性。

## ui/theme.py — 主题与通用控件

- `DARK_QSS`：暗色 QSS（表格、按钮、下拉弹层、SpinBox 等）。
- `apply_theme(app)`：`app.setStyle("Fusion")` + 应用 QSS。
- `BgPage(QWidget)`：带背景图（`res/Bg.png`）的页面基类，**仅说明页使用**。
- `ArrowSpinBox(QSpinBox)`：**无增减按钮**（`NoButtons`）的数字框，`wheelEvent` 忽略
  （滚轮穿透到父级滚动），仅点击输入修改。用于所有数字输入（回合数、数量等）。

## ui/main_window.py — 主窗口

- 4 个页签：进行中对局 / 图鉴解锁 / 成就 / 说明。
- 状态栏（右侧永久控件）：「打开当前存档位置」「选择存档目录…」「English(中英切换)」。
- `_toggle_language()`：切换语言并调用各页 `refresh_display()`（不重读文件，保留未保存编辑）。
- `_select_save_dir()`：QFileDialog 选目录 → 校验 → `config.set_save_dir` + `persist_save_dir` → 各页 `reload()`。

## ui/run_page.py — 进行中对局页

可滚动页面（QScrollArea），自上而下：

1. **基本信息**：对局 ID（只读）、回合数、已喂食。
2. **兄弟们名单**：按「职业 + 昏迷回合」分组合并显示。
   - 职业列：内嵌 `_WheelSafeComboBox`（滚轮不切换职业、点击才展开）。
   - 数量列：`ArrowSpinBox`，保存时按目标数量**增删兄弟**（`_resize_group` / `_next_dude_id`）。
   - 行背景色：清醒（ko=0）绿 / 昏迷红。
   - 分组与写回：`_build_groups()` / `_row_groups` / `_collect_table_edits()`。
3. **喂食食物（每种兄弟）**：`food` 区域；每种兄弟只能一条喂食（`_collect_food` 会拦截重复）。
   兄弟类型下拉仅限**当前拥有的特殊类型**（`_food_dude_types()`）。
4. **拥有道具（消耗品）**：`consumables_owned`（类型 + 数量，数量 0 时保存即移除）。

## ui/collection_page.py — 图鉴解锁页

- 显示**官方完整图集 451 项**（合并存档数据；未获得的项置灰显示）。
- 分类排序：职业 → 遗物 → 护身符（`COLLECTIBLE_ALL_IDS`）。
- 难度切换（难度 1/2/3，官方未分难度，数据集中在难度 1）。
- 搜索（匹配 id 与中文名）、过滤（全部/职业/道具/已金/未金…）。
- 批量按钮：全金★ / 全银★ / 清除星级（作用于完整图集，未获得项也会新增）。
- **难度同步**：`_apply_tier_sync()` 把数据源难度的解锁数据复制到目标难度（目标先清空再覆盖）。
- 写回：`_collect_edits()`（只写回已存在或勾选星级的项）+ `_recount_cached()`（重算统计缓存）。

## ui/achievement_page.py — 成就页

- 4 列：名称 / 描述 / 进度 / 完成（名称、描述随语言切换）。
- 搜索匹配 id 与中文名；批量完成/未完成/重置进度。
- 写回：`_collect_edits()`（进度 + 完成状态）。

## ui/info_page.py — 说明页

- `BgPage` 子类，显示背景图；介绍修改器功能、使用方法、支持的游戏版本。
