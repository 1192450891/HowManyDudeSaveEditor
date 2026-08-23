"""自动备份：写回前把原始存档复制到带时间戳的备份目录。"""
from __future__ import annotations

import datetime
import shutil
from pathlib import Path
from typing import Sequence

import config


def make_backup(files: Sequence[Path | str] | None = None, tag: str = "manual") -> Path | None:
    """把指定的存档文件备份到 Backup\\manual\\<timestamp>\\。

    返回创建的备份目录；若没有可备份的文件则返回 None。
    """
    files = [Path(f) for f in (files if files is not None else config.ALL_SAVE_FILES)]
    files = [f for f in files if f.exists() and f.is_file()]
    if not files:
        return None

    backup_root = config.ensure_backup_root()
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dest_dir = backup_root / f"{tag}_{ts}"
    dest_dir.mkdir(parents=True, exist_ok=True)

    for f in files:
        shutil.copy2(f, dest_dir / f.name)

    _prune_backups(backup_root)
    return dest_dir


def _prune_backups(backup_root: Path, keep: int | None = None) -> None:
    """清理过老的备份目录，只保留最近 keep 份。"""
    keep = keep if keep is not None else config.BACKUP_KEEP_COUNT
    try:
        dirs = sorted(
            (d for d in backup_root.iterdir() if d.is_dir()),
            key=lambda d: d.stat().st_mtime,
            reverse=True,
        )
    except OSError:
        return
    for old in dirs[keep:]:
        try:
            shutil.rmtree(old)
        except OSError:
            pass


def list_backups(backup_root: Path | None = None) -> list[Path]:
    """按时间倒序列出所有备份目录。"""
    backup_root = backup_root if backup_root is not None else config.BACKUP_ROOT
    if not backup_root.exists():
        return []
    try:
        return sorted(
            (d for d in backup_root.iterdir() if d.is_dir()),
            key=lambda d: d.stat().st_mtime,
            reverse=True,
        )
    except OSError:
        return []


def restore_latest(files: Sequence[Path | str] | None = None, backup_root: Path | None = None) -> list[Path]:
    """从最近一份备份恢复存档文件，返回恢复的文件列表。"""
    files = [Path(f) for f in (files if files is not None else config.ALL_SAVE_FILES)]
    backups = list_backups(backup_root)
    if not backups:
        return []

    latest = backups[0]
    restored: list[Path] = []
    for f in files:
        src = latest / f.name
        if src.exists():
            shutil.copy2(src, f)
            restored.append(f)
    return restored
