"""数据模型：对存档中各类实体的轻量封装（只做类型提示与便捷访问，不改变原数据结构）。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Dude:
    """进行中对局里的一个 Dude 单位。

    raw 直接引用原 dict，修改字段即修改原存档数据。
    """
    id: str
    raw: dict[str, Any]

    @property
    def type(self) -> str:
        return str(self.raw.get("type", ""))

    @type.setter
    def type(self, value: str) -> None:
        self.raw["type"] = value

    @property
    def hp_percent(self) -> float:
        """血量比例（0~1）。"""
        return float(self.raw.get("hp_percent", 1.0))

    @hp_percent.setter
    def hp_percent(self, value: float) -> None:
        self.raw["hp_percent"] = value

    @property
    def knockout_rounds(self) -> int:
        return int(self.raw.get("knockout_rounds", 0))

    @knockout_rounds.setter
    def knockout_rounds(self, value: int) -> None:
        self.raw["knockout_rounds"] = value

    # ---- 便捷换算：UI 用百分数 0~100 ----
    @property
    def hp_percent_display(self) -> float:
        """血量百分比（0~100），用于 UI。"""
        return self.hp_percent * 100.0

    @hp_percent_display.setter
    def hp_percent_display(self, value: float) -> None:
        self.hp_percent = value / 100.0


@dataclass
class Collectible:
    """图鉴里的一个收藏项（职业/道具/遗物/护身符）。"""
    id: str
    raw: dict[str, Any]

    @property
    def gold_star(self) -> bool:
        return bool(self.raw.get("gold_star", False))

    @gold_star.setter
    def gold_star(self, value: bool) -> None:
        self.raw["gold_star"] = value

    @property
    def silver_star(self) -> bool:
        return bool(self.raw.get("silver_star", False))

    @silver_star.setter
    def silver_star(self, value: bool) -> None:
        self.raw["silver_star"] = value

    @property
    def best_round(self) -> float:
        return float(self.raw.get("best_round", 0.0))

    @best_round.setter
    def best_round(self, value: float) -> None:
        self.raw["best_round"] = value

    @property
    def rounds_played(self) -> float:
        return float(self.raw.get("rounds_played", 0.0))

    @rounds_played.setter
    def rounds_played(self, value: float) -> None:
        self.raw["rounds_played"] = value


@dataclass
class Achievement:
    """一个成就/进度项。"""
    id: str
    raw: dict[str, Any]

    @property
    def progress(self) -> float:
        return float(self.raw.get("progress", 0.0))

    @progress.setter
    def progress(self, value: float) -> None:
        self.raw["progress"] = value

    @property
    def complete(self) -> bool:
        return bool(self.raw.get("complete", False))

    @complete.setter
    def complete(self, value: bool) -> None:
        self.raw["complete"] = value


def iter_dudes(data: dict[str, Any]) -> list[Dude]:
    """遍历 save_data 中的 dudes。"""
    dudes = data.get("dudes")
    if not isinstance(dudes, dict):
        return []
    return [Dude(did, raw) for did, raw in dudes.items()]


def get_collectibles_by_tier(global_data: dict[str, Any]) -> list[dict[str, Collectible]]:
    """返回每个 tier 的收藏项字典列表（未填的 tier 给空 dict）。"""
    tiers = global_data.get("collectibles_by_tier")
    if not isinstance(tiers, list):
        return []
    result: list[dict[str, Collectible]] = []
    for tier in tiers:
        if not isinstance(tier, dict):
            result.append({})
            continue
        result.append({cid: Collectible(cid, raw) for cid, raw in tier.items() if isinstance(raw, dict)})
    return result


def iter_achievements(global_data: dict[str, Any]) -> list[Achievement]:
    """遍历 achievement_progress。"""
    ach = global_data.get("achievement_progress")
    if not isinstance(ach, dict):
        return []
    return [Achievement(aid, raw) for aid, raw in ach.items() if isinstance(raw, dict)]
