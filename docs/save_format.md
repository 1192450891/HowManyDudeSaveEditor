# 存档数据格式与数据来源

存档位于 `C:\Users\<user>\AppData\Local\HowManyDudes\<steamid>\<saveid>\`，全部为**单行长 JSON**，
数值多为 float（如 `63.0`、`1.0`）。写回必须保持 `.0` 格式与字段顺序（见 `core/save_io.py`）。

## save_data.json — 进行中对局

关键字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `current_run_id` | str | 当前对局 id |
| `week` | float | 回合数 |
| `food_consumed` | bool | **作用未知**（推测与喂食相关）；修改器不编辑，保存时原样保留 |
| `dudes` | dict | 兄弟名单 `{id: {type, hp_percent, knockout_rounds}}`，`hp_percent` 为 0~1 |
| `consumables_owned` | dict | 拥有的消耗品 `{consumable_id: 数量}` |
| `food` | dict | 喂食 `{food_id: {id, type, secondary_stat, dude_type}}`，`type` 形如 `"ft_pretzel"` |
| `relics_owned` | dict | 拥有的遗物 `{relic_id: true}` |
| `trinkets_equipped` | dict | 装备的护身符 `{trinket_id: dude_type}` |
| `item_acquisition_order` | list | 本局获得物品的顺序（含 `type: "food"` 等） |
| `version` | str | 存档版本 |

兄弟示例：

```json
{"s0t": {"type": "cleric", "hp_percent": 1.0, "knockout_rounds": 0.0}}
```

消耗品示例：

```json
{"meteor": 1.0, "cons_pocket_dice": 3988.0}
```

喂食示例：

```json
{"ctm1": {"id": "ctm1", "type": "ft_pretzel", "secondary_stat": "attack_speed", "dude_type": "ninja"}}
```

## global.json — 总进度

| 字段 | 类型 | 说明 |
|---|---|---|
| `collectibles_by_tier` | list[dict] | 图鉴，4 元素（tier 0~3），每项 `{cid: {id, gold_star, silver_star, best_round, rounds_played}}` |
| `achievement_progress` | dict | 成就 `{aid: {progress, complete}}` |
| `collectible_counts_cached` | list[dict] | 图鉴统计缓存（保存图鉴时重算） |
| `best_runs` | dict | 最佳对局（**不在修改范围**） |

图鉴项示例：

```json
{"ab_roller": {"id": "ab_roller", "gold_star": true, "silver_star": true, "best_round": 125.0, "rounds_played": 67.0}}
```

> 官方图集实际不区分难度（当前版本所有数据集中在 tier 1）。

## 官方数据来源（翻译 / 道具清单）

游戏安装目录：`F:\STEAM\steamapps\common\How Many Dudes\`

| 文件 | 内容 |
|---|---|
| `Localization\english.json` | 全部英文文本：`strings` 是 `{key, text, sort_key}` 列表 |
| `Localization\l10n.json` | 多语言：`translations["zh-CN"]` 为简体中文（`key -> text`） |
| `achievements\achievements.json` | 成就定义（含 `name`/`description` 的多语言，含 `zh-Hans`） |

**翻译键命名规律**：

- 图鉴遗物：`relic_<cid>_name`（如 `relic_ab_roller_name`）
- 图鉴护身符：`trinket_<cid>_name`（如 `trinket_tr_bad_credit_name`）
- 图鉴职业：`dude_<type>_name`（如 `dude_cleric_name`）
- 食物：`food_ft_<food>_name`（8 种）
- 消耗品：`consumable_<id>_name`（7 种）

**注意事项**：

- 官方文本可能含零宽空格（`\u200b` 等），提取时应清洗。
- `translations.py` 由脚本从上述文件生成；如需更新，用脚本重新生成（见仓库历史/临时脚本模式），
  **不要手改数据表**。
- 图鉴完整集 = 官方全部 `*_name` 键（职业 45 + 遗物 374 + 护身符 32 = 451），
  存档仅包含已获得的 382 项；修改器合并两者显示完整图集。

## 字段约束

- 职业类型：必须非空；未知类型允许但提示。
- 血量比例 `hp_percent`：0~1。
- 昏迷回合 `knockout_rounds`：≥0 整数。
- 图鉴写回：只写回「存档已存在 或 用户勾选星级」的项，避免无意中新增未解锁项。
- 喂食：每种兄弟只能有一条喂食记录。

## 难度图鉴机制（重要）

- 游戏按「该难度实际通关 / 掉落获得的收藏」维护 `collectibles_by_tier[难度]`。
- 解锁更高难度的条件是：在上一难度为**至少 5 种兄弟类型获得金星**
  （游戏本地化键 `tier_error_not_enough_dude_types`；`tier_dude_error` 还要求高难度某类型金星需先有低难度该类型金星）。
- 若未通关某难度，直接注入该难度图鉴数据，游戏会在你**进入该难度对局并保存**时，
  按该难度实际获得的收藏**重建覆盖**。
- 要让未通关难度的注入数据生效：
  1. 注入数据后**同步更新 `collectible_counts_cached` 对应 tier**（修改器「难度数据应用」在保存时自动重算）；
  2. **不要进入该难度对局**（只到主菜单 / 图鉴界面查看），退出后数据会被保留。
- 图鉴星级含义参考 `collectible_dude_silver_explanation`：用该兄弟通关到第 N 回合才可获得对应星。
