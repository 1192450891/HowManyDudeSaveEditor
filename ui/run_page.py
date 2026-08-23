"""第一期：进行中对局编辑页（save_data.json）。

界面结构：
- 基本信息区：current_run_id / week / 金币 / 计分板（food_consumed 含义未知，暂不编辑）
- Dudes 表格：ID(只读) / 职业下拉 / 血量(%) / 昏迷回合
- 底部：恢复备份 / 保存修改
"""
from __future__ import annotations

import random
import string
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import config
import translations
from core.backup import make_backup, restore_latest
from core.models import Dude, iter_dudes
from core.save_io import (
    SaveIOError,
    dump_json,
    load_json,
    save_json_atomic,
)
from core.validators import validate_save_data_structure
from ui.theme import ArrowSpinBox


def _type_options(dudes: list[Dude]) -> list[str]:
    """返回某行的职业下拉可选项（英文 id 列表）。

    规则：基础兄弟 + 当前名单里已出现的职业（去重、排序），
    不包含名单外的新职业。
    """
    seen: set[str] = set()
    for d in dudes:
        if d.type:
            seen.add(d.type)
    options = ["basic"] + sorted(t for t in seen if t != "basic")
    return options


# 清醒/昏迷行的背景色
GREEN_BG = "#2d6a4f"
RED_BG = "#7a2e2e"


class _WheelSafeComboBox(QComboBox):
    """滚轮不切换选项，滚动事件传给父级（用于滚动表格）。

    用户希望：下拉列表仅点击后才展开；在职业位置滚动滚轮时滚动整张表格，
    而不是切换当前兄弟的职业。
    """

    def wheelEvent(self, event) -> None:
        event.ignore()


class RunPage(QWidget):
    """进行中对局编辑页。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._data: dict | None = None  # 当前加载的 save_data.json 数据
        self._dudes: list[Dude] = []
        self._row_groups: list[list[Dude]] = []  # 每行对应的兄弟组（用于写回）
        self._count_spins: list[QSpinBox] = []  # 每行数量输入框
        self._current_file: Path | None = None

        self._build_ui()
        self._load()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        # 外层：可滚动的页面容器（内容变多后可上下滚动）
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # 标题
        title = QLabel("进行中对局")
        title.setObjectName("title")
        layout.addWidget(title)
        sub = QLabel("编辑 save_data.json")
        sub.setObjectName("subtitle")
        layout.addWidget(sub)
        warn = QLabel("⚠ 强烈建议修改前先备份存档！")
        warn.setObjectName("warning")
        layout.addWidget(warn)

        # ---- 基本信息区 ----
        info_box = QGroupBox("基本信息")
        info_form = QFormLayout(info_box)

        self.run_id_edit = QLineEdit()
        self.run_id_edit.setReadOnly(True)
        info_form.addRow("对局 ID:", self.run_id_edit)

        self.week_spin = ArrowSpinBox()
        self.week_spin.setRange(0, 10_000)
        info_form.addRow("回合数:", self.week_spin)

        self.cash_spin = ArrowSpinBox()
        self.cash_spin.setRange(0, 999_999_999)
        info_form.addRow("金币:", self.cash_spin)

        # food_consumed：含义未知（推测与"喂食"相关），暂不提供编辑，
        # 保存时原样保留，避免误改破坏存档。
        # self.food_consumed_check = QCheckBox("已喂食（food_consumed）")
        # info_form.addRow("", self.food_consumed_check)

        layout.addWidget(info_box)

        # ---- Dudes 表格 ----
        dude_box = QGroupBox("兄弟们名单")
        dude_layout = QVBoxLayout(dude_box)

        self.dude_table = QTableWidget(0, 3)
        self.dude_table.setHorizontalHeaderLabels(["职业", "昏迷回合", "数量"])
        self.dude_table.verticalHeader().setVisible(False)
        self.dude_table.setAlternatingRowColors(True)
        self.dude_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.dude_table.setMinimumHeight(300)
        header = self.dude_table.horizontalHeader()
        # 固定列宽，实际比例由 _apply_column_ratios 在 resize 时设置（60% / 20% / 20%）
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setStretchLastSection(False)

        dude_layout.addWidget(self.dude_table)

        # 快捷操作行
        quick_row = QHBoxLayout()
        self.btn_all_awake = QPushButton("全部清醒")
        self.btn_all_awake.clicked.connect(self._apply_all_awake)
        quick_row.addWidget(self.btn_all_awake)
        quick_row.addStretch(1)
        dude_layout.addLayout(quick_row)

        layout.addWidget(dude_box, 1)

        # ---- 喂食食物表格 ----
        food_box = QGroupBox("喂食食物（每种兄弟）")
        food_layout = QVBoxLayout(food_box)

        self.food_table = QTableWidget(0, 3)
        self.food_table.setHorizontalHeaderLabels(["兄弟类型", "食物", "副属性"])
        self.food_table.verticalHeader().setVisible(False)
        self.food_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.food_table.setMinimumHeight(150)
        header = self.food_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        food_layout.addWidget(self.food_table)

        # 添加喂食 / 删除所选：目前有 bug，暂注释禁用（方法 _add_food / _del_food 保留未使用）
        # food_btns = QHBoxLayout()
        # self.btn_add_food = QPushButton("添加喂食")
        # self.btn_del_food = QPushButton("删除所选")
        # self.btn_add_food.clicked.connect(self._add_food)
        # self.btn_del_food.clicked.connect(self._del_food)
        # food_btns.addWidget(self.btn_add_food)
        # food_btns.addWidget(self.btn_del_food)
        # food_btns.addStretch(1)
        # food_layout.addLayout(food_btns)

        layout.addWidget(food_box)

        # ---- 拥有道具（消耗品）表格 ----
        consumables_box = QGroupBox("拥有道具（消耗品）")
        consumables_layout = QVBoxLayout(consumables_box)

        self.consumables_table = QTableWidget(0, 2)
        self.consumables_table.setHorizontalHeaderLabels(["类型", "数量"])
        self.consumables_table.verticalHeader().setVisible(False)
        self.consumables_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.consumables_table.setMinimumHeight(150)
        header = self.consumables_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        consumables_layout.addWidget(self.consumables_table)

        consumables_btns = QHBoxLayout()
        self.btn_add_consumable = QPushButton("添加道具")
        self.btn_del_consumable = QPushButton("删除所选")
        self.btn_add_consumable.clicked.connect(self._add_consumable)
        self.btn_del_consumable.clicked.connect(self._del_consumable)
        consumables_btns.addWidget(self.btn_add_consumable)
        consumables_btns.addWidget(self.btn_del_consumable)
        consumables_btns.addStretch(1)
        consumables_layout.addLayout(consumables_btns)

        layout.addWidget(consumables_box)

        # ---- 底部操作栏 ----
        action_row = QHBoxLayout()
        self.btn_restore = QPushButton("恢复最近备份")
        self.btn_save = QPushButton("保存修改")
        self.btn_save.setObjectName("primary")
        self.btn_restore.clicked.connect(self._on_restore)
        self.btn_save.clicked.connect(self._on_save)
        action_row.addWidget(self.btn_restore)
        action_row.addStretch(1)
        action_row.addWidget(self.btn_save)
        layout.addLayout(action_row)

        # 状态提示
        self.status_label = QLabel("")
        self.status_label.setObjectName("subtitle")
        layout.addWidget(self.status_label)

        scroll.setWidget(content)
        self._scroll = scroll
        outer.addWidget(scroll)

        # 无进行中的对局数据（回合数 <= 1）时的空态提示
        self.empty_label = QLabel(
            "当前没有进行中的对局数据\n"
        )
        self.empty_label.setObjectName("empty")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.hide()
        outer.addWidget(self.empty_label)

    # ------------------------------------------------------------------
    # 数据加载
    # ------------------------------------------------------------------
    def _load(self) -> None:
        """加载存档文件。"""
        self._current_file = config.SAVE_DATA_FILE
        try:
            self._data = load_json(self._current_file)
            validate_save_data_structure(self._data)
        except SaveIOError as e:
            self._data = None
            self._current_file = None
            QMessageBox.warning(self, "读取失败", str(e))
            self.status_label.setText("存档读取失败")
            return

        self._dudes = iter_dudes(self._data)
        week = self._data.get("week", 0)
        try:
            week = float(week)
        except (TypeError, ValueError):
            week = 0.0
        self._set_content_visible(week > 1)
        self._populate_info()
        self._populate_table()
        self._populate_consumables()
        self._populate_food()
        self.status_label.setText("")

    def _set_content_visible(self, visible: bool) -> None:
        """有进行中的对局数据（回合数 > 1）时显示编辑界面，否则显示空态提示。"""
        self._scroll.setVisible(visible)
        self.empty_label.setVisible(not visible)

    def _populate_info(self) -> None:
        assert self._data is not None
        self.run_id_edit.setText(str(self._data.get("current_run_id", "")))
        week = self._data.get("week", 0)
        try:
            self.week_spin.setValue(int(week))
        except (TypeError, ValueError):
            self.week_spin.setValue(0)
        try:
            self.cash_spin.setValue(int(float(self._data.get("cash", 0))))
        except (TypeError, ValueError):
            self.cash_spin.setValue(0)
        # food_consumed 含义未知，不编辑（原样保留）
        # self.food_consumed_check.setChecked(bool(self._data.get("food_consumed", False)))

    def _sort_key(self, dude: Dude) -> tuple:
        """Dudes 显示排序：职业 → 血量降序 → 昏迷升序 → ID。"""
        return (dude.type, -dude.hp_percent, dude.knockout_rounds, dude.id)

    def _sorted_dudes(self) -> list[Dude]:
        """返回按显示规则排序的 Dude 列表（不改变 self._dudes 原始顺序）。"""
        return sorted(self._dudes, key=self._sort_key)

    def _build_groups(self) -> list[tuple[str, int, list[Dude]]]:
        """按 (职业, 昏迷回合) 分组合并，返回排序后的组列表。

        每组: (type, knockout_rounds, [dude, ...])
        排序: 职业 → 血量降序（取组内最高）→ 昏迷升序
        """
        groups: dict[tuple[str, int], list[Dude]] = {}
        for dude in self._dudes:
            key = (dude.type, dude.knockout_rounds)
            groups.setdefault(key, []).append(dude)

        def gkey(item):
            (typ, ko), dudes = item
            return (typ, -max(d.hp_percent for d in dudes), ko)
        return [(typ, ko, dudes) for (typ, ko), dudes in sorted(groups.items(), key=gkey)]

    def _populate_table(self) -> None:
        all_dudes = self._sorted_dudes()
        type_opts = _type_options(all_dudes)
        groups = self._build_groups()
        self._row_groups = [group for (_, _, group) in groups]
        self._count_spins = []

        self.dude_table.setRowCount(len(groups))
        for row, (typ, ko, group) in enumerate(groups):
            # 职业：内嵌 QComboBox（下拉箭头常显，提示明显；滚轮不切换职业）
            combo = _WheelSafeComboBox()
            for t in type_opts:
                combo.addItem(config.dude_type_display(t), t)  # 显示中文，data 存英文 id
            idx = combo.findData(typ)
            combo.setCurrentIndex(idx if idx >= 0 else 0)
            self.dude_table.setCellWidget(row, 0, combo)

            # 昏迷回合（可编辑）
            ko_item = QTableWidgetItem(str(ko))
            self.dude_table.setItem(row, 1, ko_item)

            # 数量（可修改，QSpinBox 增减）
            count_spin = ArrowSpinBox()
            count_spin.setRange(0, 9999)
            count_spin.setValue(len(group))
            self.dude_table.setCellWidget(row, 2, count_spin)
            self._count_spins.append(count_spin)

            # 背景色：清醒（昏迷回合=0）绿色，昏迷红色
            color = GREEN_BG if ko == 0 else RED_BG
            combo.setStyleSheet(
                f"QComboBox {{ background-color: {color}; }}"
                "QComboBox QAbstractItemView { background-color: #2c2c44; color: #e0e0e8; "
                "selection-background-color: #4a6cf7; selection-color: #ffffff; }"
            )
            ko_item.setBackground(QColor(color))
            count_spin.setStyleSheet(
                f"QSpinBox {{ background-color: {color}; color: #e0e0e8; border: 1px solid #3f3f55; }}"
            )

        self._apply_column_ratios()

    # ------------------------------------------------------------------
    # 布局：职业 60% / 昏迷回合 20% / 数量 20%
    # ------------------------------------------------------------------
    def _apply_column_ratios(self) -> None:
        """按表格可用宽度把三列设置为 60% / 20% / 20%。"""
        w = self.dude_table.viewport().width()
        if w <= 0:
            return
        self.dude_table.setColumnWidth(0, max(120, int(w * 0.60)))
        self.dude_table.setColumnWidth(1, max(60, int(w * 0.20)))
        self.dude_table.setColumnWidth(2, max(60, int(w * 0.20)))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_column_ratios()

    # ------------------------------------------------------------------
    # 快捷操作
    # ------------------------------------------------------------------
    def _apply_all_awake(self) -> None:
        for dude in self._dudes:
            dude.knockout_rounds = 0
            dude.hp_percent = 1.0  # 清醒 = 满血
        self._populate_table()
        self.status_label.setText("已将所有兄弟设为清醒 (0 回合，满血)")

    # ------------------------------------------------------------------
    # 拥有道具（消耗品）
    # ------------------------------------------------------------------
    def _populate_consumables(self) -> None:
        if self._data is None:
            return
        owned = self._data.get("consumables_owned")
        if not isinstance(owned, dict):
            owned = {}
        self.consumables_table.setRowCount(0)
        for cid, count in sorted(owned.items()):
            row = self.consumables_table.rowCount()
            self.consumables_table.insertRow(row)
            combo = _WheelSafeComboBox()
            for opt in translations.CONSUMABLE_IDS:
                combo.addItem(translations.consumable_display(opt), opt)
            idx = combo.findData(cid)
            combo.setCurrentIndex(idx if idx >= 0 else 0)
            self.consumables_table.setCellWidget(row, 0, combo)
            spin = ArrowSpinBox()
            spin.setRange(0, 9_999_999)
            try:
                spin.setValue(int(float(count)))
            except (TypeError, ValueError):
                spin.setValue(0)
            self.consumables_table.setCellWidget(row, 1, spin)

    def _add_consumable(self) -> None:
        row = self.consumables_table.rowCount()
        self.consumables_table.insertRow(row)
        combo = _WheelSafeComboBox()
        for opt in translations.CONSUMABLE_IDS:
            combo.addItem(translations.consumable_display(opt), opt)
        self.consumables_table.setCellWidget(row, 0, combo)
        spin = ArrowSpinBox()
        spin.setRange(0, 9_999_999)
        spin.setValue(1)
        self.consumables_table.setCellWidget(row, 1, spin)

    def _del_consumable(self) -> None:
        row = self.consumables_table.currentRow()
        if row >= 0:
            self.consumables_table.removeRow(row)

    def _collect_consumables(self) -> None:
        """把道具表格写回 consumables_owned（数量为 0 的行会被移除）。"""
        if self._data is None:
            return
        owned: dict = {}
        for row in range(self.consumables_table.rowCount()):
            combo = self.consumables_table.cellWidget(row, 0)
            spin = self.consumables_table.cellWidget(row, 1)
            if not isinstance(combo, QComboBox) or not isinstance(spin, QSpinBox):
                continue
            cid = combo.currentData()
            if not cid:
                continue
            count = spin.value()
            if count <= 0:
                continue
            owned[cid] = float(count)
        self._data["consumables_owned"] = owned

    # ------------------------------------------------------------------
    # 喂食食物
    # ------------------------------------------------------------------
    def _food_dude_types(self) -> list[str]:
        """喂食的兄弟类型选项：当前拥有的特殊兄弟类型（排除基础兄弟，无特殊时以基础兜底）。"""
        opts = [t for t in _type_options(self._dudes) if t != "basic"]
        return opts or ["basic"]

    def _populate_food(self) -> None:
        if self._data is None:
            return
        food = self._data.get("food")
        if not isinstance(food, dict):
            food = {}
        self.food_table.setRowCount(0)
        for fid, raw in sorted(food.items()):
            if not isinstance(raw, dict):
                continue
            row = self.food_table.rowCount()
            self.food_table.insertRow(row)

            dude_combo = _WheelSafeComboBox()
            for t in self._food_dude_types():
                dude_combo.addItem(config.dude_type_display(t), t)
            dude_idx = dude_combo.findData(raw.get("dude_type"))
            dude_combo.setCurrentIndex(dude_idx if dude_idx >= 0 else 0)
            self.food_table.setCellWidget(row, 0, dude_combo)

            food_combo = _WheelSafeComboBox()
            for opt in translations.FOOD_IDS:
                food_combo.addItem(translations.food_display(opt), opt)
            food_id = str(raw.get("type", ""))
            if food_id.startswith("ft_"):
                food_id = food_id[3:]
            fidx = food_combo.findData(food_id)
            food_combo.setCurrentIndex(fidx if fidx >= 0 else 0)
            self.food_table.setCellWidget(row, 1, food_combo)

            stat_combo = _WheelSafeComboBox()
            for sid in translations.STAT_IDS:
                stat_combo.addItem(translations.stat_display(sid), sid)
            cur_stat = str(raw.get("secondary_stat", ""))
            sidx = stat_combo.findData(cur_stat)
            stat_combo.setCurrentIndex(sidx if sidx >= 0 else 0)
            self.food_table.setCellWidget(row, 2, stat_combo)

    def _add_food(self) -> None:
        # 每种兄弟只能有一条喂食记录：新行默认选一个未占用的兄弟类型
        occupied = set()
        for r in range(self.food_table.rowCount()):
            w = self.food_table.cellWidget(r, 0)
            if isinstance(w, QComboBox) and w.currentData():
                occupied.add(w.currentData())
        available = [t for t in self._food_dude_types() if t not in occupied]
        if not available:
            QMessageBox.information(
                self, "无法添加",
                "每种兄弟只能有一条喂食记录，当前所有兄弟都已有喂食。\n可先修改或删除现有记录。",
            )
            return
        default_type = available[0]
        row = self.food_table.rowCount()
        self.food_table.insertRow(row)
        dude_combo = _WheelSafeComboBox()
        for t in self._food_dude_types():
            dude_combo.addItem(config.dude_type_display(t), t)
        dude_combo.setCurrentIndex(dude_combo.findData(default_type))
        self.food_table.setCellWidget(row, 0, dude_combo)
        food_combo = _WheelSafeComboBox()
        for opt in translations.FOOD_IDS:
            food_combo.addItem(translations.food_display(opt), opt)
        self.food_table.setCellWidget(row, 1, food_combo)
        stat_combo = _WheelSafeComboBox()
        for sid in translations.STAT_IDS:
            stat_combo.addItem(translations.stat_display(sid), sid)
        stat_combo.setCurrentIndex(stat_combo.findData("attack_speed"))  # 默认非空，避免存档不被识别
        self.food_table.setCellWidget(row, 2, stat_combo)

    def _del_food(self) -> None:
        row = self.food_table.currentRow()
        if row >= 0:
            self.food_table.removeRow(row)

    def _collect_food(self) -> None:
        """把食物表格写回 food（每条 {id, type, secondary_stat, dude_type}）。"""
        if self._data is None:
            return
        old_food = self._data.get("food")
        old_by_id = old_food if isinstance(old_food, dict) else {}
        # 按 (dude_type, type) 索引旧记录，便于复用 id / 副属性
        old_by_key: dict[tuple, dict] = {}
        old_by_dude: dict[str, list[dict]] = {}
        for raw in old_by_id.values():
            if isinstance(raw, dict):
                old_by_key[(str(raw.get("dude_type", "")), str(raw.get("type", "")))] = raw
                old_by_dude.setdefault(str(raw.get("dude_type", "")), []).append(raw)
        used = set(old_by_id.keys())
        n = 1
        while f"ctm{n}" in used:
            n += 1
        result: dict = {}
        seen_dude: set[str] = set()
        for row in range(self.food_table.rowCount()):
            dude_combo = self.food_table.cellWidget(row, 0)
            food_combo = self.food_table.cellWidget(row, 1)
            stat_combo = self.food_table.cellWidget(row, 2)
            if not isinstance(dude_combo, QComboBox) or not isinstance(food_combo, QComboBox):
                continue
            dude_type = dude_combo.currentData()
            food_id = food_combo.currentData()
            if not dude_type or not food_id:
                continue
            if dude_type in seen_dude:
                raise SaveIOError(
                    f"第 {row + 1} 行：兄弟类型「{config.dude_type_display(dude_type)}」出现多条喂食记录，每种兄弟只能有一条。"
                )
            seen_dude.add(dude_type)
            ft = f"ft_{food_id}"
            raw = old_by_key.get((dude_type, ft))
            if raw is None:
                # 同兄弟类型时尽量复用原 id（即使食物类型已修改）
                for c in old_by_dude.get(dude_type, []):
                    cid = str(c.get("id", ""))
                    if cid and cid not in result:
                        raw = c
                        break
            new_id = str(raw.get("id", "")) if raw is not None else ""
            if not new_id or new_id in result:
                while f"ctm{n}" in used or f"ctm{n}" in result:
                    n += 1
                new_id = f"ctm{n}"
                n += 1
            secondary = stat_combo.currentData() if isinstance(stat_combo, QComboBox) else ""
            if not secondary and raw is not None:
                secondary = str(raw.get("secondary_stat", ""))
            result[new_id] = {
                "id": new_id,
                "type": ft,
                "secondary_stat": secondary,
                "dude_type": dude_type,
            }
        self._data["food"] = result

    # ------------------------------------------------------------------
    # 数量增删辅助
    # ------------------------------------------------------------------
    def _next_dude_id(self) -> str:
        """生成一个不与现有兄弟冲突的新 id。"""
        existing = set(self._data.get("dudes", {}).keys()) if self._data else set()
        while True:
            new_id = "".join(random.choices(string.ascii_lowercase + string.digits, k=3))
            if new_id not in existing:
                return new_id

    def _resize_group(self, group: list[Dude], target: int) -> None:
        """把一组兄弟的数量调整为 target（不足则新增，超出则删除）。"""
        if self._data is None:
            return
        cur = len(group)
        if target == cur:
            return
        dudes_dict = self._data.get("dudes")
        if not isinstance(dudes_dict, dict):
            dudes_dict = {}
            self._data["dudes"] = dudes_dict
        if target < cur:
            for dude in group[target:]:
                dudes_dict.pop(dude.id, None)
                if dude in self._dudes:
                    self._dudes.remove(dude)
            del group[target:]
        else:
            tmpl_type = group[0].type if group else "basic"
            for _ in range(target - cur):
                new_id = self._next_dude_id()
                raw: dict = {"type": tmpl_type, "hp_percent": 1.0, "knockout_rounds": 0.0}
                dudes_dict[new_id] = raw
                dude = Dude(new_id, raw)
                self._dudes.append(dude)
                group.append(dude)

    # ------------------------------------------------------------------
    # 保存 / 恢复
    # ------------------------------------------------------------------
    def _collect_table_edits(self) -> None:
        """把表格中的编辑写回 self._data（含校验）。

        表格每行是一组兄弟（同职业+同昏迷回合），修改应用到该组所有兄弟。
        血量与昏迷联动：清醒（昏迷回合=0）= 满血 100%，昏迷 = 0%。
        """
        if len(self._row_groups) != self.dude_table.rowCount():
            raise SaveIOError("内部状态不一致：分组与表格行数不符")

        for row, group in enumerate(self._row_groups):
            if not group:
                continue

            # 职业：从内嵌 QComboBox 读取英文 id
            combo = self.dude_table.cellWidget(row, 0)
            if isinstance(combo, QComboBox):
                type_id = combo.currentData()
            else:
                type_id = None
            if not type_id:
                raise SaveIOError(f"第 {row + 1} 行：职业不能为空")

            ko_text = self.dude_table.item(row, 1).text().strip()
            try:
                ko = int(ko_text)
                if ko < 0:
                    raise ValueError
            except ValueError:
                raise SaveIOError(f"第 {row + 1} 行：昏迷回合必须是 ≥0 的整数") from None

            # 目标数量（内嵌 QSpinBox 可修改）
            spin = self.dude_table.cellWidget(row, 2)
            target = spin.value() if isinstance(spin, QSpinBox) else len(group)
            self._resize_group(group, target)
            if not group:
                continue

            for dude in group:
                dude.type = type_id
                dude.knockout_rounds = ko
                # 清醒 => 满血；昏迷 => 0 血
                dude.hp_percent = 1.0 if ko == 0 else 0.0

        # week
        assert self._data is not None
        self._data["week"] = float(self.week_spin.value())
        self._data["cash"] = float(self.cash_spin.value())
        # food_consumed 含义未知，不做修改（原样保留存档值）
        # self._data["food_consumed"] = self.food_consumed_check.isChecked()
        self._collect_consumables()
        self._collect_food()

    def _on_save(self) -> None:
        if self._data is None or self._current_file is None:
            QMessageBox.warning(self, "无法保存", "当前没有加载存档")
            return

        try:
            self._collect_table_edits()
        except SaveIOError as e:
            QMessageBox.warning(self, "校验失败", str(e))
            return

        try:
            # 备份后原子写回
            backup_dir = make_backup([self._current_file], tag="before_save")
            save_json_atomic(self._current_file, self._data)
        except SaveIOError as e:
            QMessageBox.critical(self, "保存失败", str(e))
            return

        msg = f"保存成功: {self._current_file.name}"
        if backup_dir:
            msg += f"\n已备份到: {backup_dir.name}"
        QMessageBox.information(self, "完成", msg)
        self.status_label.setText(msg)

    def _on_restore(self) -> None:
        if self._current_file is None:
            QMessageBox.warning(self, "无法恢复", "当前没有加载存档")
            return
        ret = QMessageBox.question(
            self, "恢复备份",
            "将从最近一份备份覆盖当前存档，确定继续？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if ret != QMessageBox.Yes:
            return
        restored = restore_latest([self._current_file])
        if not restored:
            QMessageBox.information(self, "无备份", "没有找到任何备份")
            return
        QMessageBox.information(self, "恢复完成", "已从最近备份恢复")
        self._load()

    # 重新加载（供外部调用，如切换到本页时刷新）
    def reload(self) -> None:
        self._load()

    def refresh_display(self) -> None:
        """语言切换后刷新显示（不重读文件，保留未保存编辑）。"""
        self._populate_table()
        self._populate_consumables()
        self._populate_food()
