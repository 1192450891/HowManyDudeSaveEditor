"""M1 自测脚本：验证 core 数据层的读取、备份、原子写回、格式保持。

用法（在项目根目录）：
    python test_core.py

默认读取真实存档路径；可用环境变量 HMD_SAVE_DIR 指向测试目录。
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import config
from core.backup import list_backups, make_backup, restore_latest
from core.models import get_collectibles_by_tier, iter_achievements, iter_dudes
from core.save_io import SaveIOError, dump_json, load_json, save_json_atomic
from core.validators import (
    validate_hp_percent_display,
    validate_knockout_rounds,
    validate_save_data_structure,
    validate_week,
)

FAILURES: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    status = "PASS" if cond else "FAIL"
    print(f"  [{status}] {name}" + (f"  ({detail})" if detail else ""))
    if not cond:
        FAILURES.append(name)


def main() -> int:
    print(f"存档目录: {config.SAVE_DIR}")
    print(f"  save_data: {config.SAVE_DATA_FILE}")
    print(f"  global:    {config.GLOBAL_FILE}")

    # 1) 读取真实存档
    print("\n== 1. 读取存档 ==")
    try:
        save_data = load_json(config.SAVE_DATA_FILE)
        check("save_data.json 可解析", True, f"顶层键数={len(save_data) if isinstance(save_data, dict) else '?'}")
    except SaveIOError as e:
        check("save_data.json 可解析", False, str(e))
        save_data = None

    try:
        global_data = load_json(config.GLOBAL_FILE)
        check("global.json 可解析", True, f"顶层键数={len(global_data) if isinstance(global_data, dict) else '?'}")
    except SaveIOError as e:
        check("global.json 可解析", False, str(e))
        global_data = None

    # 2) 结构校验
    print("\n== 2. 结构校验 ==")
    if save_data is not None:
        try:
            validate_save_data_structure(save_data)
            check("save_data 结构合法", True)
        except SaveIOError as e:
            check("save_data 结构合法", False, str(e))

    # 3) 数据统计
    print("\n== 3. 数据统计 ==")
    if save_data is not None:
        dudes = iter_dudes(save_data)
        check("dudes 可遍历", True, f"共 {len(dudes)} 个 Dude")
        if dudes:
            d = dudes[0]
            check(
                "Dude 字段读取",
                d.id and d.type and 0.0 <= d.hp_percent <= 1.0,
                f"id={d.id} type={d.type} hp={d.hp_percent:.3f} ko={d.knockout_rounds}",
            )
            # 百分数换算
            pct = d.hp_percent * 100.0
            check("血量百分数换算", abs(pct - round(pct, 6)) < 1e-6, f"{d.hp_percent:.4f} -> {pct:.2f}%")

    if global_data is not None:
        tiers = get_collectibles_by_tier(global_data)
        total_collectibles = sum(len(t) for t in tiers)
        check("collectibles_by_tier 可遍历", total_collectibles > 0, f"共 {total_collectibles} 条")
        ach = iter_achievements(global_data)
        check("achievement_progress 可遍历", len(ach) > 0, f"共 {len(ach)} 条")

    # 4) 格式保持（dump 后数字保持 .0）
    print("\n== 4. 数字格式保持 ==")
    sample = {"week": 63.0, "rank": 1.0, "hp": 0.76923076923076927, "flag": True, "n": 3}
    out = dump_json(sample)
    # 注意：JSON 中数字/布尔不带引号，这里用键名+冒号来定位
    check("week 63.0 保持为 63.0", '"week":63.0' in out, out)
    check("rank 1.0 保持为 1.0", '"rank":1.0' in out)
    check("小数（repr 最短表示）", '"hp":0.7692307692307693' in out)
    check("bool 保持为 true", '"flag":true' in out)
    check("int 保持为 int", '"n":3' in out)

    # 5) 校验器
    print("\n== 5. 校验器 ==")
    check("week 校验", validate_week(63.0) == 63)
    check("血量百分比校验", validate_hp_percent_display(100.0) == 1.0 and validate_hp_percent_display(50.0) == 0.5)
    check("昏迷回合校验", validate_knockout_rounds(3.0) == 3)

    # 6) 备份与原子写（写到一个临时副本目录，绝不碰真实存档）
    print("\n== 6. 备份 + 原子写（使用临时副本） ==")
    tmp_root = Path(".") / "_tmp_core_test"
    if tmp_root.exists():
        shutil.rmtree(tmp_root)
    tmp_root.mkdir(parents=True)

    if save_data is not None:
        tmp_file = tmp_root / "save_data.json"
        tmp_file.write_text(dump_json(save_data), encoding="utf-8")

        # 1) 用百分数修改第一个 Dude 血量到 100%
        data2 = load_json(tmp_file)
        dudes2 = iter_dudes(data2)
        if dudes2:
            dudes2[0].hp_percent_display = 100.0
        save_json_atomic(tmp_file, data2)

        # 2) 验证写回后可解析、字段保留、血量已改
        data3 = load_json(tmp_file)
        check("原子写回后可解析", True)
        check("写回后保留 dudes", isinstance(data3, dict) and "dudes" in data3)
        check("写回后保留未知键", isinstance(data3, dict) and "current_run_id" in data3)
        check("写回后无临时文件残留", not list(tmp_root.glob("*.tmp")))
        dudes3 = iter_dudes(data3)
        if dudes3:
            check(
                "血量百分数写回生效",
                abs(dudes3[0].hp_percent - 1.0) < 1e-9,
                f"hp={dudes3[0].hp_percent:.4f}",
            )

        # 备份测试（把备份根临时指向临时目录，绝不碰真实 Backup）
        orig_backup_root = config.BACKUP_ROOT
        tmp_backup_root = tmp_root / "backup"
        try:
            config.BACKUP_ROOT = tmp_backup_root
            bkp = make_backup([tmp_file], tag="coretest")
            check("make_backup 创建备份目录", bkp is not None and bkp.exists())
            backups = list_backups()
            check("list_backups 非空", len(backups) >= 1)
        finally:
            config.BACKUP_ROOT = orig_backup_root
    else:
        check("备份测试跳过（真实存档不可读）", True, "skipped")

    # 清理临时目录
    shutil.rmtree(tmp_root, ignore_errors=True)

    print("\n" + ("=" * 40))
    if FAILURES:
        print(f"结果: {len(FAILURES)} 项失败 -> {FAILURES}")
        return 1
    print("结果: 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
