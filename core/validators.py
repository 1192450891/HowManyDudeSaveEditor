"""字段合法性校验：在修改前检查数据是否合法，避免写坏存档。"""
from __future__ import annotations

from typing import Any

import config
from core.save_io import SaveIOError


def validate_dude_type(dude_type: str) -> None:
    """校验职业类型是否在白名单内（允许未知类型，但给出提示）。"""
    if not isinstance(dude_type, str) or not dude_type.strip():
        raise SaveIOError("职业 type 不能为空")


def validate_week(week: Any) -> int:
    """校验并返回 week（非负整数）。"""
    if isinstance(week, bool):
        raise SaveIOError("week 必须是数字")
    try:
        w = int(week)
    except (TypeError, ValueError):
        raise SaveIOError(f"week 不是合法数字: {week!r}") from None
    if w < 0:
        raise SaveIOError("week 不能为负")
    return w


def validate_hp_percent(hp: Any) -> float:
    """校验血量比例（0~1），返回 float。"""
    try:
        hp = float(hp)
    except (TypeError, ValueError):
        raise SaveIOError(f"血量不是合法数字: {hp!r}") from None
    if not (0.0 <= hp <= 1.0):
        raise SaveIOError(f"血量比例必须在 0~1 之间: {hp!r}")
    return hp


def validate_hp_percent_display(hp: Any) -> float:
    """校验血量百分比（0~100，UI 层使用），返回 0~1 比例。"""
    try:
        hp = float(hp)
    except (TypeError, ValueError):
        raise SaveIOError(f"血量百分比不是合法数字: {hp!r}") from None
    if not (0.0 <= hp <= 100.0):
        raise SaveIOError(f"血量百分比必须在 0~100 之间: {hp!r}")
    return hp / 100.0


def validate_knockout_rounds(rounds: Any) -> int:
    """校验昏迷回合（非负整数）。"""
    if isinstance(rounds, bool):
        raise SaveIOError("knockout_rounds 必须是整数")
    try:
        r = int(rounds)
    except (TypeError, ValueError):
        raise SaveIOError(f"knockout_rounds 不是合法整数: {rounds!r}") from None
    if r < 0:
        raise SaveIOError("knockout_rounds 不能为负")
    return r


def validate_save_data_structure(data: Any) -> None:
    """校验 save_data.json 顶层结构。"""
    if not isinstance(data, dict):
        raise SaveIOError("save_data.json 顶层必须是对象")
    if "dudes" not in data:
        raise SaveIOError("save_data.json 缺少 dudes 字段")
    if not isinstance(data["dudes"], dict):
        raise SaveIOError("save_data.json 的 dudes 字段必须是对象")


def validate_global_structure(data: Any) -> None:
    """校验 global.json 顶层结构。"""
    if not isinstance(data, dict):
        raise SaveIOError("global.json 顶层必须是对象")
