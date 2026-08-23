"""全局配置：存档路径、备份目录、白名单等。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import translations

# ---------------------------------------------------------------------------
# 存档根目录
# 默认: C:\Users\<user>\AppData\Local\HowManyDudes\<steamid>\<saveid>\
# ---------------------------------------------------------------------------

def _default_save_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) / "HowManyDudes" if local else Path.home() / "AppData" / "Local" / "HowManyDudes"
    # 跳过已知的非存档目录（备份/截图/联机模式等）
    skip_names = {"Backup", "Screenshots", "Rumpus"}
    try:
        for steam_dir in sorted(base.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not (steam_dir.is_dir() and steam_dir.name.isdigit()):
                continue
            candidates = [
                d for d in steam_dir.iterdir()
                if d.is_dir() and d.name not in skip_names
            ]
            # 优先选择包含 save_data.json 的目录（真正的存档槽位）
            for save_dir in sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True):
                if (save_dir / "save_data.json").exists():
                    return save_dir
            # 兜底：没有 save_data.json 时选最近更新的目录
            if candidates:
                return max(candidates, key=lambda p: p.stat().st_mtime)
    except OSError:
        pass
    return base

# ---------------------------------------------------------------------------
# 存档目录解析
# 优先级：环境变量 HMD_SAVE_DIR > 用户手动选择的存档目录（持久化） > 自动探测
# ---------------------------------------------------------------------------
def _config_dir() -> Path:
    """修改器自身的配置目录（用于记住用户选择的存档路径）。"""
    local = os.environ.get("LOCALAPPDATA")
    return Path(local) / "HowManyDudesSaveEditor" if local else Path.home() / ".howmanydudes_save_editor"


# 记录用户手动选择的存档目录的文件
PERSIST_DIR_FILE = _config_dir() / "save_dir.txt"


def _load_persisted_save_dir() -> Path | None:
    """读取上次用户手动选择的存档目录（若仍存在）。"""
    try:
        if PERSIST_DIR_FILE.is_file():
            p = Path(PERSIST_DIR_FILE.read_text(encoding="utf-8").strip())
            if p.is_dir():
                return p
    except OSError:
        pass
    return None


def _resolve_save_dir() -> Path:
    """按优先级确定存档目录。"""
    env = os.environ.get("HMD_SAVE_DIR")
    if env:
        return Path(env)
    persisted = _load_persisted_save_dir()
    if persisted is not None:
        return persisted
    return _default_save_dir()


# 存档目录（可被环境变量 HMD_SAVE_DIR 覆盖，便于测试）
SAVE_DIR = Path(_resolve_save_dir())

SAVE_DATA_FILE = SAVE_DIR / "save_data.json"   # 进行中对局
GLOBAL_FILE = SAVE_DIR / "global.json"         # 总进度（成就/图鉴）
SETTINGS_FILE = SAVE_DIR / "settings.json"     # 图形设置（一般不改）

ALL_SAVE_FILES = [SAVE_DATA_FILE, GLOBAL_FILE, SETTINGS_FILE]

# 备份根目录：<存档目录>\..\Backup\manual\ 下，带时间戳
BACKUP_ROOT = SAVE_DIR.parent / "Backup" / "manual"


def set_save_dir(path: Path) -> Path:
    """切换存档目录并更新相关常量（各页面 reload 后会读取新路径）。"""
    global SAVE_DIR, SAVE_DATA_FILE, GLOBAL_FILE, SETTINGS_FILE, ALL_SAVE_FILES, BACKUP_ROOT
    path = Path(path).resolve()
    SAVE_DIR = path
    SAVE_DATA_FILE = path / "save_data.json"
    GLOBAL_FILE = path / "global.json"
    SETTINGS_FILE = path / "settings.json"
    ALL_SAVE_FILES = [SAVE_DATA_FILE, GLOBAL_FILE, SETTINGS_FILE]
    BACKUP_ROOT = path.parent / "Backup" / "manual"
    return path


def persist_save_dir(path: Path) -> None:
    """记住用户手动选择的存档目录，下次启动自动使用。"""
    try:
        d = _config_dir()
        d.mkdir(parents=True, exist_ok=True)
        PERSIST_DIR_FILE.write_text(str(path), encoding="utf-8")
    except OSError:
        pass


def resource_path(rel: str) -> Path:
    """返回资源文件路径（兼容 PyInstaller 打包）。

    打包为单文件 exe 后，资源被打进 exe 内并解压到 sys._MEIPASS；
    开发运行时资源在项目根目录。
    """
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / rel
    return Path(__file__).resolve().parent / rel

# 备份保留的最多份数
BACKUP_KEEP_COUNT = 20

# ---------------------------------------------------------------------------
# 职业白名单（从存档数据归纳）
# ---------------------------------------------------------------------------
DUDE_TYPES = [
    "basic", "cleric", "farmer", "ninja", "samurai", "paladin",
    "hacker", "cave", "western", "knight", "viking", "dentist",
    "alien", "spartan", "bard", "ranger", "construction",
    "vampire", "ghost", "lich", "druid", "warlock",
    "zombie", "assassin", "mutant", "necromancer", "psionic",
    "electrician", "finance", "manager", "cyborg", "quantum",
    "time", "trooper", "pirate", "explorer", "medic", "wizard",
    "chef", "general", "frankendude",
]

# 职业中文显示名（用于 UI 显示；无官方中文，为自行翻译）
DUDE_TYPE_NAMES = {
    "basic": "基础",
    "cleric": "牧师",
    "farmer": "农夫",
    "ninja": "忍者",
    "samurai": "武士",
    "paladin": "圣骑士",
    "hacker": "黑客",
    "cave": "穴居人",
    "western": "西部牛仔",
    "knight": "骑士",
    "viking": "维京人",
    "dentist": "牙医",
    "alien": "外星人",
    "spartan": "斯巴达人",
    "bard": "吟游诗人",
    "ranger": "游侠",
    "construction": "建筑工",
    "vampire": "吸血鬼",
    "ghost": "幽灵",
    "lich": "巫妖",
    "druid": "德鲁伊",
    "warlock": "术士",
    "zombie": "僵尸",
    "assassin": "刺客",
    "mutant": "变种人",
    "necromancer": "死灵法师",
    "psionic": "念力者",
    "electrician": "电工",
    "finance": "金融家",
    "manager": "经理",
    "cyborg": "赛博格",
    "quantum": "量子人",
    "time": "时间行者",
    "trooper": "突击兵",
    "pirate": "海盗",
    "explorer": "探险家",
    "medic": "军医",
    "wizard": "法师",
    "chef": "厨师",
    "general": "将军",
    "frankendude": "弗兰肯斯坦",
}

# 反向映射：中文名 -> 英文 id
DUDE_TYPE_IDS = {v: k for k, v in DUDE_TYPE_NAMES.items()}


def set_language(lang: str) -> None:
    """切换显示语言："zh" 中文 / "en" English。"""
    translations.set_language(lang)


def get_language() -> str:
    """返回当前显示语言。"""
    return translations.get_language()


def dude_type_display(dude_type: str) -> str:
    """返回职业的显示名（支持中英切换）；未知类型原样返回。"""
    if translations.get_language() == "en":
        return translations.DUDE_TYPE_NAMES_EN.get(dude_type, dude_type)
    base = DUDE_TYPE_NAMES.get(dude_type, dude_type)
    return f"{base}兄弟"


def dude_type_from_display(text: str) -> str:
    """把界面显示的职业名（中文 + 兄弟）还原为英文 id。

    兼容输入：'牧师兄弟' / '牧师' / 'cleric' 都能正确还原。
    """
    text = text.strip()
    if text in DUDE_TYPE_IDS:
        return DUDE_TYPE_IDS[text]
    if text.endswith("兄弟"):
        stripped = text[:-2]
        if stripped in DUDE_TYPE_IDS:
            return DUDE_TYPE_IDS[stripped]
    return text


# ---------------------------------------------------------------------------
# 成就中文名（来源：游戏官方 achievements.json 简体中文）
# ---------------------------------------------------------------------------
ACHIEVEMENT_NAMES: dict[str, str] = {
    "absolute_unit": "巨无霸",
    "action_master": "主角光环",
    "actuary": "精算师",
    "all_you_can_eat": "尽情享用",
    "alternative_medicine": "替代疗法",
    "anger_management": "愤怒管理",
    "anonymous": "匿名者",
    "big_bunga": "超级崩嘎",
    "big_pumpers": "输出拉满",
    "boss_win": "Boss克星",
    "cant_touch_this": "碰不到我",
    "cleavin_steven": "一路顺劈",
    "coupon_clipper": "优惠券达人",
    "crit_damage": "终极暴击",
    "dancing_shoes": "舞鞋",
    "de_boned": "剔骨",
    "dont_tase_me": "就在这里发电",
    "doomer": "厄运使者",
    "dude_explorer": "尝鲜兄弟",
    "dude_master": "兄弟大师",
    "dude_of_the_day": "今日最佳兄弟",
    "employed_master": "朝九晚五",
    "fair_trade": "公平交易",
    "family_dude": "顾家兄弟",
    "fantasy_master": "兄与地下城",
    "g_o_a_t_crusher": "超羊克星",
    "gambling_problem": "本来用得上的",
    "i_wasnt_worried": "没在怕的",
    "im_every_dude": "我为人人",
    "iron_dude": "铁人兄弟",
    "its_over_3_000": "爆表战力",
    "ive_seen_things": "大开眼界",
    "ive_seen_too_much": "见多识广",
    "juggler": "抛接达人",
    "liches_get_stitches": "巫妖作妖",
    "mdude": "兄弟绅士",
    "mob_mentality": "乌合之众",
    "necrodudicon": "死灵兄弟之书",
    "never_felt_better": "状态绝佳",
    "no_thanks": "还是免了",
    "nuclear_codes": "核弹密码",
    "on_the_move": "步履不停",
    "out_of_stock": "卖光了",
    "overdue_charges": "滞纳金",
    "profit_driven_dude": "逐利兄弟",
    "retaliation": "睚眦必报",
    "safe_space": "安全空间",
    "sci_fi_master": "曲速前进",
    "self_help": "自救",
    "sensitivity_training": "敏感度训练",
    "silver_star_dude": "银星兄弟",
    "single_minded_dude": "专一兄弟",
    "support_squad": "支援团队",
    "the_g_o_a_t": "超羊",
    "the_perfect_crit": "完美暴击",
    "thirsty_dude": "兄弟好渴",
    "tier2": "节节败退",
    "tier_3": "寰宇之力",
    "toddlers": "婴儿潮",
    "trinket_tinkerer": "饰品工匠",
    "try_to_hit_me": "来打我呀",
    "undead_master": "凉爽的夏夜",
    "universal_dude": "通用兄弟",
    "warrior_master": "好战之人",
    "way_of_the_fist": "拳之奥义",
    "who_needs_healing": "不用奶我",
    "yoink": "顺手牵羊",
    "yolo": "及时行乐",
    "you_in_particular": "就针对你",
}


# ---------------------------------------------------------------------------
# 成就中文描述（来源：游戏官方 achievements.json 简体中文）
# ---------------------------------------------------------------------------
ACHIEVEMENT_DESCRIPTIONS: dict[str, str] = {
    "absolute_unit": "使一名兄弟长到至少1,000厘米高。",
    "action_master": "用仅由动作家族兄弟组成的队伍赢得一局游戏。",
    "actuary": "在单局游戏中收集价值至少$2,000的人寿保险赔付。",
    "all_you_can_eat": "在单场战斗中击败至少100只螃蟹。",
    "alternative_medicine": "在单场战斗中，令一种兄弟类型使用行医执照提供50,000治疗。",
    "anger_management": "在一场战斗中使一名维京兄弟达到200层洛基之手。",
    "anonymous": "在单场战斗中使用黑客兄弟生成至少100个系统漏洞。",
    "big_bunga": "使一名兄弟投掷一个造成4,000伤害的崩嘎。",
    "big_pumpers": "使用此队伍赢得一局游戏：忍者、法师、游侠、电工和大兵。",
    "boss_win": "赢得一场Boss战。",
    "cant_touch_this": "在一场战斗中，使单名兄弟拥有至少5,000点临时生命值。",
    "cleavin_steven": "在一场战斗中使一名兄弟达到1,000%顺劈。",
    "coupon_clipper": "使用优惠券遗物以折扣价购买100件遗物。",
    "crit_damage": "在一场战斗中使一名兄弟达到1,500%暴击伤害。",
    "dancing_shoes": "在一场战斗中使一名兄弟达到70%闪避。",
    "de_boned": "在单场战斗中使一名兄弟通过墓碑遗物生成3名骷髅兄弟。",
    "dont_tase_me": "在一场战斗中使用电击枪造成250,000伤害。",
    "doomer": "在单场战斗中使用木乃伊兄弟的厄运诅咒造成300,000伤害。",
    "dude_explorer": "为每个兄弟家族中的至少一种兄弟类型赢得一颗金星。",
    "dude_master": "为单个兄弟及其遗物赢得所有的金星。",
    "dude_of_the_day": "赢得一局每日兄弟。",
    "employed_master": "用仅由社畜家族兄弟组成的队伍赢得一局游戏。",
    "fair_trade": "借给拾荒兄弟一件遗物。",
    "family_dude": "为一个兄弟家族中的所有兄弟和遗物赢得金星。",
    "fantasy_master": "用仅由奇幻家族兄弟组成的队伍赢得一局游戏。",
    "g_o_a_t_crusher": "在15秒内击败超羊及其所有爪牙。",
    "gambling_problem": "在借给拾荒兄弟2件遗物的情况下输掉一局游戏。",
    "i_wasnt_worried": "在单场战斗中触发100次救援且未失败。",
    "im_every_dude": "发现所有兄弟类型。",
    "iron_dude": "在所有Boss战中都不使用消耗品的情况下赢得一局游戏。",
    "its_over_3_000": "在一场战斗中使一种兄弟类型造成至少3,000的平均秒伤。",
    "ive_seen_things": "发现20个收集品。",
    "ive_seen_too_much": "发现所有收集品。",
    "juggler": "在单场战斗中用陨石将同一名敌人击飞3次。",
    "liches_get_stitches": "在一场战斗中使一名兄弟达到10层亡魂。",
    "mdude": "拥有至少20层绅士软帽饰品的情况下赢得一局游戏。",
    "mob_mentality": "在兄弟驯导师处不训练任何普通兄弟的情况下赢得一局游戏。",
    "necrodudicon": "在单场战斗中召唤至少300名骷髅兄弟。",
    "never_felt_better": "使一名兄弟达到1,000最大生命值。",
    "no_thanks": "在单场战斗中避免3,000,000点伤害。",
    "nuclear_codes": "发射一枚核弹。",
    "on_the_move": "使用此队伍赢得一局游戏：牛仔、外星、武士、探险家和法师。",
    "out_of_stock": "为商人兄弟的店铺补货100次。",
    "overdue_charges": "使用不良信用饰品在单名兄弟身上积累1,000蓄积伤害。",
    "profit_driven_dude": "在单局游戏中从商务兄弟处赚取$30,000利润。",
    "retaliation": "使用此队伍赢得一局游戏：灵能、特工、圣骑士、斯巴达和德鲁伊。",
    "safe_space": "在3局不同的游戏中为兄弟们提供心理治疗。",
    "sci_fi_master": "用仅由科幻家族兄弟组成的队伍赢得一局游戏。",
    "self_help": "使一名兄弟达到15%再生。",
    "sensitivity_training": "使用来自5个不同兄弟家族的兄弟以及一件来自走私兄弟的遗物赢得一局游戏。",
    "silver_star_dude": "赢得一场银星Boss战。",
    "single_minded_dude": "在名册中至少有40名同一类型的兄弟的情况下赢得一局游戏。",
    "support_squad": "使用此队伍赢得一局游戏：外星、将军、巫妖、时间和经理。",
    "the_g_o_a_t": "击败超羊，于难度1中赢得一颗金星。",
    "the_perfect_crit": "在一场战斗中使一名兄弟达到67%暴击率。",
    "thirsty_dude": "整局游戏中不使用任何兄弟快乐水的情况下通关第80回合。",
    "tier2": "击败杀人蜈蚣，于难度2中赢得一颗金星",
    "tier_3": "赢得难度3的最终Boss战。",
    "toddlers": "击败50,000个熊孩子。",
    "trinket_tinkerer": "发现所有饰品。",
    "try_to_hit_me": "偏转1,000,000次攻击。",
    "undead_master": "用仅由不死族家族兄弟组成的队伍赢得一局游戏。",
    "universal_dude": "为所有通用遗物赢得金星。",
    "warrior_master": "用仅由战士家族兄弟组成的队伍赢得一局游戏。",
    "way_of_the_fist": "在一场战斗中使一名兄弟达到15攻速。",
    "who_needs_healing": "生成50,000,000临时生命值。",
    "yoink": "窃取10,000,000生命值。",
    "yolo": "在商务兄弟处投资阔绰套餐。",
    "you_in_particular": "在至少有20名敌人存在时，用闪电瓶电击单个目标。",
}


def achievement_display(achievement_id: str) -> str:
    """返回成就的显示名（支持中英切换）；无翻译时返回英文 id。"""
    return translations.achievement_display(achievement_id)


def achievement_description(achievement_id: str) -> str:
    """返回成就的描述（支持中英切换）；无翻译时返回空字符串。"""
    return translations.achievement_description(achievement_id)


# ---------------------------------------------------------------------------
# 图鉴收藏项中文名（职业复用 DUDE_TYPE_NAMES，道具为自行翻译）
# ---------------------------------------------------------------------------
COLLECTIBLE_NAMES: dict[str, str] = {
    # --- 基础武器/道具 ---
    "ab_roller": "腹肌滚轮",
    "ancient_sword": "古剑",
    "bagpipes": "风笛",
    "bamboo_practice": "竹练习桩",
    "bat_wings": "蝙蝠翼",
    "battle_standard": "战旗",
    "bean_burrito": "豆子卷饼",
    "belted_greaves": "束带护胫",
    "black_sheep": "害群之马",
    "blacksmith_hammer": "铁匠锤",
    "blood_bag": "血袋",
    "blood_siphon": "吸血器",
    "bloody_talisman": "血腥护符",
    "bone_axe": "骨斧",
    "bone_broth": "骨汤",
    "bonfire": "篝火",
    "bony_backhand": "骨手背",
    "book_of_shadows": "暗影之书",
    "booming_voice": "洪亮嗓音",
    "brain_in_a_jar": "罐中之脑",
    "caboose": "守车（火车尾厢）",
    "caged_tiger": "笼中猛虎",
    "calcium_pills": "钙片",
    "captains_hat": "船长帽",
    "chestplate": "胸甲",
    "combat_boots": "战斗靴",
    "combat_radio": "战斗电台",
    "copper_bolts": "铜螺栓",
    "death_mask": "死亡面具",
    "death_rattle": "临终喉音",
    "dog_tag": "军籍牌",
    "dudeplicator": "兄弟复制器",
    "ectoplasm_vial": "灵质瓶",
    "epinephrine": "肾上腺素",
    "expired_skin_cream": "过期护肤霜",
    "explosive_innards": "爆炸内脏",
    "fairy_ring": "仙环（蘑菇圈）",
    "false_fangs": "假獠牙",
    "flaming_skull": "烈焰骷髅",
    "frenzy_stone": "狂暴石",
    "fresh_sheets": "洁净床单",
    "frilled_shoulderpads": "褶边护肩",
    "gold_star": "金星",
    "gravestone": "墓碑",
    "grog": "朗姆酒",
    "half_full_glass": "半满水杯",
    "hand_sanitizer": "免洗洗手液",
    "haunted_mirror": "闹鬼之镜",
    "healthcare": "医疗保险",
    "helmet": "头盔",
    "hidden_daggers": "隐藏匕首",
    "hollow_fangs": "中空獠牙",
    "imposing_podium": "威严讲台",
    "keep_calm_poster": "保持冷静海报",
    "knucklebones": "指节骨",
    "leaky_heart_valve": "渗漏心脏瓣膜",
    "leather_bracer": "皮革护腕",
    "lieutenant_sigil": "中尉徽章",
    "liquid_courage": "液态勇气",
    "living_hand": "活体之手",
    "living_will": "生前遗嘱",
    "loaded_dice": "灌铅骰子",
    "lokis_arm": "洛基之臂",
    "loyalty_card": "会员卡",
    "medical_bag": "医疗包",
    "mobius_strip": "莫比乌斯带",
    "morphine": "吗啡",
    "motivational_poster": "励志海报",
    "naginata": "薙刀",
    "necronomicon": "死灵之书",
    "odin_statue": "奥丁雕像",
    "organ_bucket": "器官桶",
    "organ_donor_list": "器官捐献名单",
    "parry_buckler": "招架小圆盾",
    "phantasm_crystal": "幻影水晶",
    "possessed_urn": "附身骨灰瓮",
    "pumpkin_latte": "南瓜拿铁",
    "purple_heart": "紫心勋章",
    "ritual_dagger": "仪式匕首",
    "rotting_steak": "腐肉牛排",
    "rubber_glove": "橡胶手套",
    "runic_tattoo": "符文纹身",
    "scroll_of_mockery": "嘲讽卷轴",
    "sewing_kit": "针线包",
    "shadow_dagger": "影之匕首",
    "shadow_skin": "暗影之皮",
    "shield_spikes": "盾刺",
    "smelling_salts": "嗅盐",
    "smoke_bomb": "烟雾弹",
    "soul_reliquary": "灵魂圣物匣",
    "spooky_doll": "诡异玩偶",
    "sturdy_helmet": "坚固头盔",
    "talking_head": "会说话的头颅",
    "tattered_shoes": "破旧鞋子",
    "tosei_gusoku": "当世具足（日式铠甲）",
    "tourniquet": "止血带",
    "tower_shield": "塔盾",
    "unit_tattoo": "单位纹身",
    "venomous_lipstick": "剧毒口红",
    "wakizashi": "胁差",
    "warhorn": "战号角",
    "willing_flesh": "自愿之肉",
    "winged_shoes": "带翼之鞋",
    "wolfskin_cloak": "狼皮斗篷",
    # --- r_ 遗物 ---
    "r_ablative_shield": "烧蚀护盾",
    "r_alchemy_table": "炼金台",
    "r_ancient_idol": "古老神像",
    "r_andon_cord": "安灯绳",
    "r_antifragility_implant": "反脆弱植入体",
    "r_arcane_monocle": "奥术单片眼镜",
    "r_arsenal": "军械库",
    "r_aspis": "阿斯皮斯盾",
    "r_bag_of_bones": "一袋骨头",
    "r_bandage": "绷带",
    "r_bandoleer": "弹药带",
    "r_barrel_of_oranges": "一桶橙子",
    "r_bass_drum": "低音鼓",
    "r_battle_hymn": "战歌",
    "r_beam_splitter": "分束器",
    "r_bear_arms": "熊臂",
    "r_bear_back": "熊背",
    "r_bear_grill": "熊烤架",
    "r_bear_hug": "熊抱",
    "r_bear_knuckle": "熊拳",
    "r_bear_mace": "熊狼牙棒",
    "r_blaze_of_glory": "荣光烈焰",
    "r_blow_dart": "吹箭",
    "r_bonus_check": "奖金支票",
    "r_boombox": "收音机音箱",
    "r_brain_implant": "大脑植入体",
    "r_brilliant_smile": "闪亮笑容",
    "r_bullet_time": "子弹时间",
    "r_butterfly_stinger": "蝴蝶毒刺",
    "r_catering_truck": "餐车",
    "r_causal_chain": "因果链",
    "r_cave_painting": "洞穴壁画",
    "r_championship_belt": "冠军腰带",
    "r_chore_list": "家务清单",
    "r_chrono_towel": "时空毛巾",
    "r_circuit_breaker": "断路器",
    "r_cloning_tank": "克隆槽",
    "r_cobra_juice": "眼镜蛇汁",
    "r_conduit": "导线管",
    "r_cosmic_geode": "宇宙晶洞",
    "r_coupon": "优惠券",
    "r_cutlass": "弯刀",
    "r_dancing_shoes": "跳舞鞋",
    "r_dark_wand": "黑暗魔杖",
    "r_deadline": "截止期限",
    "r_dental_drill": "牙科钻",
    "r_dental_explorer": "牙科探针",
    "r_dissection_kit": "解剖套件",
    "r_diversified_portfolio": "多元化投资组合",
    "r_dory": "多利矛",
    "r_dream_fortress": "梦境堡垒",
    "r_duality": "二元性",
    "r_electrical_tape": "电工胶带",
    "r_ember_staff": "余烬法杖",
    "r_emergency_ring": "应急戒指",
    "r_employee_award": "员工奖",
    "r_enchanted_girdle": "附魔腰带",
    "r_everburning_torch": "永恒燃烧火把",
    "r_evil_quill": "邪恶羽毛笔",
    "r_false_face": "假面",
    "r_financial_calculator": "金融计算器",
    "r_focus_mitts": "专注拳套",
    "r_forcefield": "力场",
    "r_fossilizer": "化石器",
    "r_fountain_of_youth": "青春之泉",
    "r_frog_bottle": "青蛙瓶",
    "r_fuzzy_socks": "毛绒袜",
    "r_golden_glove": "金手套",
    "r_golden_shield": "金盾",
    "r_grappling_dummy": "格斗训练假人",
    "r_ground_wire": "接地线",
    "r_growth_hormone": "生长激素",
    "r_hair_of_the_dog": "狗毛疗法",
    "r_hair_trigger": "微力扳机",
    "r_hammer_belt": "锤带",
    "r_hammer_of_smiting": "击碎之锤",
    "r_hard_hat": "安全帽",
    "r_hardtack": "硬饼干",
    "r_heart_boxers": "爱心拳击短裤",
    "r_heating_pad": "加热垫",
    "r_heroic_medal": "英雄勋章",
    "r_holy_symbol": "圣徽",
    "r_holy_water": "圣水",
    "r_ice_bath": "冰浴",
    "r_incense_holder": "香炉",
    "r_incident_calendar": "事故日历",
    "r_inertia_bubble": "惯性泡泡",
    "r_intercom": "对讲机",
    "r_ion_storm": "离子风暴",
    "r_jazz_flute": "爵士长笛",
    "r_jobs_ad": "招聘广告",
    "r_keratin_sheet": "角蛋白片",
    "r_laughing_gas": "笑气",
    "r_lava_pendant": "熔岩吊坠",
    "r_leveraged_buyout": "杠杆收购",
    "r_life_insurance": "人寿保险",
    "r_lightning_rod": "避雷针",
    "r_line_of_credit": "信用额度",
    "r_lint_roller": "粘毛滚筒",
    "r_liquid_metal": "液态金属",
    "r_lunch_pail": "午餐盒",
    "r_mag_boots": "磁力靴",
    "r_mana_collector": "法力收集器",
    "r_marrow_leech": "骨髓水蛭",
    "r_marrow_scooper": "骨髓勺",
    "r_medallion_of_vengeance": "复仇勋章",
    "r_medical_nanites": "医疗纳米机器人",
    "r_memento_mori": "死亡纪念品",
    "r_memory_cube": "记忆方块",
    "r_mental_wall": "心灵之墙",
    "r_metronome": "节拍器",
    "r_milkshake": "奶昔",
    "r_mind_spike": "心灵尖刺",
    "r_mise_en_place": "备料就绪",
    "r_mouthguard": "护齿",
    "r_mouthwash": "漱口水",
    "r_nailgun": "射钉枪",
    "r_nebulizer": "雾化器",
    "r_neural_net": "神经网络",
    "r_nft": "非同质化代币",
    "r_nuclear_codes": "核密码",
    "r_ohdang_button": "噢天按钮",
    "r_old_jacket": "旧夹克",
    "r_old_tooth": "旧牙齿",
    "r_open_floor_plan": "开放式办公布局",
    "r_oregano": "牛至",
    "r_overactive_amygdala": "过度活跃杏仁核",
    "r_overcharged_amp": "过充放大器",
    "r_oversized_pauldrons": "巨型护肩",
    "r_parrot": "鹦鹉",
    "r_particle_accelerator": "粒子加速器",
    "r_peg_leg": "假腿",
    "r_pizza_party": "披萨派对",
    "r_plague_mask": "瘟疫面具",
    "r_plot_armor": "主角光环",
    "r_pneumatic_fist": "气动拳",
    "r_pocket_flask": "随身酒壶",
    "r_pocket_obelisk": "口袋方尖碑",
    "r_pocket_singularity": "口袋奇点",
    "r_postmortem": "事后复盘",
    "r_power_siphon": "能量虹吸",
    "r_probe": "探测器",
    "r_psychic_hood": "心灵兜帽",
    "r_quantum_entanglement": "量子纠缠",
    "r_quantum_tunnel": "量子隧道",
    "r_quark_nugget": "夸克块",
    "r_rad_infusion": "辐射注射",
    "r_retainer": "保持器",
    "r_retractable_shield": "伸缩盾",
    "r_rewinder": "倒带器",
    "r_ring_of_shielding": "护盾之戒",
    "r_river_raft": "河筏",
    "r_rto_mandate": "返岗令",
    "r_rum_cask": "朗姆酒桶",
    "r_rush_order": "加急订单",
    "r_safety_glasses": "护目镜",
    "r_scales_of_death": "死亡之秤",
    "r_schrodingers_box": "薛定谔之盒",
    "r_scorpion_stinger": "蝎尾毒刺",
    "r_script_kitty": "脚本猫咪",
    "r_scythe": "镰刀",
    "r_sensitivity_training": "敏感性培训",
    "r_sequined_vest": "亮片马甲",
    "r_shadowy_funnel": "暗影漏斗",
    "r_shield_belt": "护盾腰带",
    "r_shock_helmet": "电击头盔",
    "r_snapback_sneakers": "棒球帽板鞋",
    "r_soul_chain": "灵魂锁链",
    "r_special_sauce": "秘制酱料",
    "r_spell_book": "法术书",
    "r_spirit_bomb": "灵魂炸弹",
    "r_spray_n_pray": "边扫边祷",
    "r_sprinkler": "洒水器",
    "r_stasis_cube": "停滞立方",
    "r_steel_toed_boots": "钢头靴",
    "r_superposition": "叠加态",
    "r_supply_drop": "补给空投",
    "r_tape_measure": "卷尺",
    "r_target_painter": "目标涂装",
    "r_targeting_computer": "瞄准计算机",
    "r_tax_break": "税务减免",
    "r_tax_evasion": "逃税",
    "r_team_jersey": "队服",
    "r_thoughts_and_prayers": "祝福与祈祷",
    "r_ticking_clock": "滴答时钟",
    "r_time_dilator": "时间膨胀器",
    "r_time_trigger": "时间触发器",
    "r_tinderbox": "火绒盒",
    "r_tiny_mirror": "小镜子",
    "r_trench_coat": "风衣",
    "r_tuning_fork": "音叉",
    "r_two_sided_scroll": "双面卷轴",
    "r_ufo_wax": "不明飞行蜡",
    "r_uncanny_ledger": "诡秘账本",
    "r_unholy_grail": "亵渎圣杯",
    "r_unstable_plasmid": "不稳定质粒",
    "r_valkyrie_amulet": "女武神护符",
    "r_vault": "金库",
    "r_velvet_robe": "天鹅绒长袍",
    "r_venom_gland": "毒腺",
    "r_viral_load": "病毒载量",
    "r_waffle_fries": "华夫薯条",
    "r_warp_deck": "曲速甲板",
    "r_wave_function": "波函数",
    "r_wifi_adapter": "无线网卡",
    "r_wire_stripper": "剥线钳",
    "r_wrist_blade": "腕刃",
    "r_zinc_finger": "锌指",
    # --- tr_ 护身符 ---
    "tr_bad_credit": "不良信用",
    "tr_bag_of_nuts": "一袋坚果",
    "tr_bongos": "邦戈鼓",
    "tr_crazy_straw": "弯曲吸管",
    "tr_fedora": "软呢帽",
    "tr_folding_chair": "折叠椅",
    "tr_friendship_bracelet": "友谊手链",
    "tr_glass_cannon": "玻璃大炮",
    "tr_grudge_bangle": "怨恨手镯",
    "tr_kinetic_shield": "动能护盾",
    "tr_laser_pointer": "激光笔",
    "tr_medical_license": "行医执照",
    "tr_neckbrace": "颈托",
    "tr_overcharged_battery": "过充电池",
    "tr_peace_pipe": "和平烟斗",
    "tr_pet_rock": "宠物石头",
    "tr_rage_alarm": "愤怒闹钟",
    "tr_receipts": "收据",
    "tr_rizz": "魅力",
    "tr_rocket_pants": "火箭裤",
    "tr_scrubs": "手术服",
    "tr_shock_boots": "电击靴",
    "tr_smart_medicine": "智能药物",
    "tr_smoke_cloak": "烟雾斗篷",
    "tr_tank_treads": "坦克履带",
    "tr_therapy": "心理治疗",
    "tr_twisted_statue": "扭曲雕像",
    "tr_vampiric_tattoo": "吸血纹身",
    "tr_wind_totem": "风图腾",
    "tr_wrist_blade": "腕刃",
}

# 职业也算图鉴收藏项
for _dtype, _dname in DUDE_TYPE_NAMES.items():
    COLLECTIBLE_NAMES.setdefault(_dtype, _dname)


def collectible_display(cid: str) -> str:
    """返回图鉴收藏项的显示名（支持中英切换）；无翻译时返回英文 id。"""
    return translations.collectible_display(cid)

# 最低/最高血量百分比（UI 用百分数，0~100）
HP_MIN_PERCENT = 0.0
HP_MAX_PERCENT = 100.0


def ensure_backup_root() -> Path:
    """确保备份目录存在，返回备份根目录。"""
    BACKUP_ROOT.mkdir(parents=True, exist_ok=True)
    return BACKUP_ROOT
