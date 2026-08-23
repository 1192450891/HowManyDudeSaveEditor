"""JSON 读取与原子写回，尽量保留存档原始格式。

核心原则：
1. 保留字段顺序（Python dict 天然有序，解析顺序即写入顺序）
2. 保留未知字段（绝不全量重建）
3. 数字格式：整数型 float 写成 `63.0`，保留原 float 类型
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

import sys
if sys.version_info >= (3, 9):
    from typing import Callable


class SaveIOError(Exception):
    """存档读写相关的错误。"""


def load_json(path: Path | str) -> Any:
    """读取 JSON 文件，返回解析后的对象。

    单行长 JSON 也能正常解析。
    """
    path = Path(path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise SaveIOError(f"存档文件不存在: {path}") from None
    except json.JSONDecodeError as e:
        raise SaveIOError(f"存档文件 JSON 解析失败: {path} ({e})") from None
    except OSError as e:
        raise SaveIOError(f"读取存档失败: {path} ({e})") from None


def _to_float_literal(value: float) -> str:
    """把 float 转成 JSON 字面量字符串。

    - 整数型 float（63.0）-> '63.0'
    - 非整数 float 原样
    """
    if value.is_integer():
        return f"{int(value)}.0"
    return repr(value)


def _dump_value(value: Any) -> str:
    """将任意 JSON 兼容值转成字符串，保持 float 的 `.0` 形式。"""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _to_float_literal(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if value is None:
        return "null"
    if isinstance(value, list):
        return "[" + ",".join(_dump_value(v) for v in value) + "]"
    if isinstance(value, dict):
        parts = []
        for k, v in value.items():
            parts.append(json.dumps(str(k), ensure_ascii=False) + ":" + _dump_value(v))
        return "{" + ",".join(parts) + "}"
    raise SaveIOError(f"无法序列化的值类型: {type(value)}")


def dump_json(data: Any) -> str:
    """把 Python 对象序列化成紧凑 JSON 字符串。

    关键点：整数型 float（如 63.0）输出为 `63.0`，与游戏原格式一致。
    """
    return _dump_value(data)


def save_json_atomic(path: Path | str, data: Any) -> None:
    """原子写回 JSON：先写临时文件，再 os.replace 替换原文件。

    这样即使写入中途崩溃，原文件也不会损坏。
    """
    path = Path(path)
    content = dump_json(data)

    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp", prefix=".save_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        # 可选：写入后刷新到磁盘
        os.replace(tmp_path, path)
    except OSError as e:
        # 失败时清理临时文件
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise SaveIOError(f"写入存档失败: {path} ({e})") from None


def validate_dudes(dudes: Any) -> None:
    """校验 dudes 结构：dict[str, dict]。"""
    if not isinstance(dudes, dict):
        raise SaveIOError("dudes 字段必须是对象（dict）")


def round_int(value: Any) -> int:
    """把值安全转成 int；无法转换时抛错。"""
    if isinstance(value, bool):
        raise SaveIOError(f"不是合法整数: {value!r}")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise SaveIOError(f"不是合法整数: {value!r}") from None


def clamp_percent(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    """把百分比数值限制在 [lo, hi]，并保证是 float。"""
    return float(max(lo, min(hi, float(value))))
