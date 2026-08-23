"""第二期：图鉴解锁页（global.json -> collectibles_by_tier）。

界面结构：
- 顶部：Tier 切换 + 搜索框 + 过滤下拉
- 表格：ID / 银星☑ / 金星☑ / best_round / rounds_played
- 批量按钮：全金 / 全银 / 清除
- 保存时重算 collectible_counts_cached 并写回 global.json
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import config
import translations
from core.backup import make_backup, restore_latest
from core.models import Collectible, get_collectibles_by_tier
from core.save_io import SaveIOError, load_json, save_json_atomic
from core.validators import validate_global_structure

# 过滤选项
FILTER_ALL = "全部"
FILTER_GOLD = "已金"
FILTER_NO_GOLD = "未金"
FILTER_SILVER = "已银"
FILTER_NO_SILVER = "未银"
FILTER_DUDE = "职业"
FILTER_ITEM = "道具/遗物/护身符"

_TIER_NAMES = {1: "难度 1", 2: "难度 2", 3: "难度 3"}


class CollectionPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._data: dict | None = None
        self._current_file: Path | None = None
        self._tiers: list[dict[str, Collectible]] = []  # 每个 tier 的 {id: Collectible}
        self._current_tier = 0
        self._warned_tiers: set[int] = set()  # 已提示过“无游玩记录”的难度

        self._build_ui()
        self._load()

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        title = QLabel("图鉴解锁")
        title.setObjectName("title")
        layout.addWidget(title)
        sub = QLabel("编辑 global.json 的 collectibles_by_tier — 每职业/道具的难度星级解锁记录")
        sub.setObjectName("subtitle")
        layout.addWidget(sub)
        warn = QLabel("⚠ 强烈建议修改前先备份存档！")
        warn.setObjectName("warning")
        layout.addWidget(warn)

        # ---- 顶部控制栏 ----
        controls = QHBoxLayout()

        controls.addWidget(QLabel("难度:"))
        self.tier_combo = QComboBox()
        # 只显示难度 1/2/3（tier 0 为空档，不展示）；itemData 存实际 tier 索引
        for tier in sorted(_TIER_NAMES):
            self.tier_combo.addItem(_TIER_NAMES[tier], tier)
        self.tier_combo.currentIndexChanged.connect(self._on_tier_changed)
        controls.addWidget(self.tier_combo)

        controls.addSpacing(12)
        controls.addWidget(QLabel("搜索:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入 ID 关键词过滤…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._apply_filter)
        controls.addWidget(self.search_edit, 1)

        controls.addWidget(QLabel("过滤:"))
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(
            [FILTER_ALL, FILTER_DUDE, FILTER_ITEM, FILTER_GOLD, FILTER_NO_GOLD, FILTER_SILVER, FILTER_NO_SILVER]
        )
        self.filter_combo.currentTextChanged.connect(self._apply_filter)
        controls.addWidget(self.filter_combo)

        layout.addLayout(controls)

        # ---- 难度数据同步 ----
        sync_row = QHBoxLayout()
        sync_row.addWidget(QLabel("难度数据应用:"))
        self.sync_src_combo = QComboBox()
        self.sync_dst_combo = QComboBox()
        for tier in sorted(_TIER_NAMES):
            self.sync_src_combo.addItem(_TIER_NAMES[tier], tier)
            self.sync_dst_combo.addItem(_TIER_NAMES[tier], tier)
        self.btn_sync = QPushButton("应用")
        self.btn_sync.setToolTip("把数据源难度的解锁数据同步到目标难度")
        self.btn_sync.clicked.connect(self._apply_tier_sync)
        sync_row.addWidget(self.sync_src_combo)
        sync_row.addWidget(QLabel("→ 目标"))
        sync_row.addWidget(self.sync_dst_combo)
        sync_row.addWidget(self.btn_sync)
        sync_hint = QLabel("将某个难度的数据覆盖目标难度的数据")
        sync_hint.setStyleSheet("color: #8a8a9a;")
        sync_row.addWidget(sync_hint)
        sync_row.addStretch(1)
        layout.addLayout(sync_row)

        # ---- 表格 ----
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["名称", "银星", "金星", "最佳回合", "出场次数"])
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table, 1)

        # ---- 批量按钮 ----
        batch = QHBoxLayout()
        self.btn_all_gold = QPushButton("全部金★")
        self.btn_all_silver = QPushButton("全部银★")
        self.btn_clear = QPushButton("清除星级")
        self.btn_all_gold.clicked.connect(lambda: self._batch_stars(True, True))
        self.btn_all_silver.clicked.connect(lambda: self._batch_stars(True, False))
        self.btn_clear.clicked.connect(lambda: self._batch_stars(False, None))
        batch.addWidget(self.btn_all_gold)
        batch.addWidget(self.btn_all_silver)
        batch.addWidget(self.btn_clear)
        batch.addStretch(1)
        layout.addLayout(batch)

        # ---- 底部操作 ----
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

        self.status_label = QLabel("")
        self.status_label.setObjectName("subtitle")
        layout.addWidget(self.status_label)

    # ------------------------------------------------------------------
    def _load(self) -> None:
        self._current_file = config.GLOBAL_FILE
        try:
            self._data = load_json(self._current_file)
            validate_global_structure(self._data)
        except SaveIOError as e:
            self._data = None
            self._current_file = None
            QMessageBox.warning(self, "读取失败", str(e))
            self.status_label.setText("存档读取失败")
            return

        self._tiers = get_collectibles_by_tier(self._data)
        # 默认定位到第一个非空 tier（避免打开看到空表格），跳过难度 0
        first_nonempty = next(
            (i for i, t in enumerate(self._tiers) if t and i in _TIER_NAMES),
            0,
        )
        target_idx = self.tier_combo.findData(first_nonempty)
        if target_idx >= 0 and target_idx != self.tier_combo.currentIndex():
            # 用 blockSignals 避免重复 populate
            self.tier_combo.blockSignals(True)
            self.tier_combo.setCurrentIndex(target_idx)
            self.tier_combo.blockSignals(False)
        self._current_tier = first_nonempty
        self._populate_table()
        self.status_label.setText(f"已加载: {self._current_file.name}")

    def _on_tier_changed(self, index: int) -> None:
        data = self.tier_combo.itemData(index)
        self._current_tier = data if data is not None else 0
        self._populate_table()
        # 该难度若没有游玩记录，游戏不会认可其图鉴修改，提示一次（每个难度仅提示一次）
        if data is not None and data in _TIER_NAMES and not self._has_play_record(data) and data not in self._warned_tiers:
            self._warned_tiers.add(data)
            QMessageBox.information(
                self, "需要游玩记录",
                f"当前难度「{_TIER_NAMES[data]}」还没有游玩记录，游戏不会认可对该难度图鉴数据的修改。\n"
                "建议先在游戏中完成一把该难度的对局，再回来修改。",
            )

    def _current_collectibles(self) -> dict[str, Collectible]:
        if self._current_tier < len(self._tiers):
            return self._tiers[self._current_tier]
        return {}

    def _populate_table(self) -> None:
        coll = self._current_collectibles()
        # 完整图集：官方全集 id（职业→遗物→护身符 顺序），合并存档数据
        items: list[tuple[str, Collectible, bool]] = []  # (cid, collectible, 是否未获得)
        for cid in translations.COLLECTIBLE_ALL_IDS:
            c = coll.get(cid)
            is_new = c is None
            if c is None:
                c = Collectible(cid, {"id": cid})
            items.append((cid, c, is_new))

        search = self.search_edit.text().strip().lower()
        filt = self.filter_combo.currentText()

        self.table.setRowCount(0)
        self.table.setSortingEnabled(False)
        for cid, c, is_new in items:
            if cid == "basic":
                continue  # 隐藏普通兄弟（basic）
            if search and search not in cid.lower() and search not in config.collectible_display(cid).lower():
                continue
            if not self._match_filter(c, filt):
                continue

            row = self.table.rowCount()
            self.table.insertRow(row)

            # 名称（显示中文，UserRole 存原 id；未获得项置灰）
            name_item = QTableWidgetItem(config.collectible_display(cid))
            name_item.setData(Qt.UserRole, cid)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            if is_new:
                name_item.setForeground(Qt.gray)
            self.table.setItem(row, 0, name_item)

            silver_item = QTableWidgetItem()
            silver_item.setFlags(silver_item.flags() | Qt.ItemIsUserCheckable)
            silver_item.setCheckState(Qt.Checked if c.silver_star else Qt.Unchecked)
            silver_item.setData(Qt.UserRole, cid)  # 记录 collectible id
            self.table.setItem(row, 1, silver_item)

            gold_item = QTableWidgetItem()
            gold_item.setFlags(gold_item.flags() | Qt.ItemIsUserCheckable)
            gold_item.setCheckState(Qt.Checked if c.gold_star else Qt.Unchecked)
            gold_item.setData(Qt.UserRole, cid)
            self.table.setItem(row, 2, gold_item)

            self.table.setItem(row, 3, QTableWidgetItem(f"{c.best_round:.0f}"))
            self.table.setItem(row, 4, QTableWidgetItem(f"{c.rounds_played:.0f}"))

    def _match_filter(self, c: Collectible, filt: str) -> bool:
        if filt == FILTER_ALL:
            return True
        if filt == FILTER_GOLD:
            return c.gold_star
        if filt == FILTER_NO_GOLD:
            return not c.gold_star
        if filt == FILTER_SILVER:
            return c.silver_star
        if filt == FILTER_NO_SILVER:
            return not c.silver_star
        if filt == FILTER_DUDE:
            return translations.collectible_category(c.id) == 0
        if filt == FILTER_ITEM:
            return translations.collectible_category(c.id) != 0
        return True

    def _apply_filter(self) -> None:
        self._populate_table()

    # ------------------------------------------------------------------
    def _batch_stars(self, set_gold: bool, gold_value: bool | None) -> None:
        """批量设置星级（作用于官方完整图集，未获得项也会新增）。

        set_gold=True 且 gold_value=True -> 全金+全银；gold_value=False -> 全银；set_gold=False -> 清除。
        """
        coll = self._current_collectibles()
        for cid in translations.COLLECTIBLE_ALL_IDS:
            if cid == "basic":
                continue  # 隐藏普通兄弟（basic）
            c = coll.get(cid)
            if c is None:
                c = Collectible(cid, {"id": cid})
                coll[cid] = c
            if set_gold:
                c.silver_star = True
                c.gold_star = bool(gold_value)
            else:
                c.silver_star = False
                c.gold_star = False
        self._populate_table()

    def _apply_tier_sync(self) -> None:
        """把数据源难度的解锁数据同步到目标难度。"""
        src = self.sync_src_combo.currentData()
        dst = self.sync_dst_combo.currentData()
        if src == dst:
            QMessageBox.information(self, "提示", "数据源与目标难度相同，无需同步")
            return
        if src >= len(self._tiers) or dst >= len(self._tiers):
            QMessageBox.warning(self, "同步失败", "难度索引超出范围")
            return
        # 目标难度需要至少一把该难度的游玩记录，游戏才会认可其图鉴数据
        if not self._has_play_record(dst):
            QMessageBox.information(
                self, "需要游玩记录",
                f"要应用 / 修改难度「{_TIER_NAMES.get(dst, dst)}」的数据，需要至少实际完成过一把该难度的游戏。\n"
                "请先在游戏中完成一把该难度的对局，再回来同步。",
            )
            return
        src_dict = self._tiers[src]
        if not src_dict:
            QMessageBox.warning(self, "同步失败", f"数据源难度 {_TIER_NAMES.get(src, src)} 没有解锁数据")
            return
        dst_dict = self._tiers[dst]
        dst_dict.clear()
        for cid, c in src_dict.items():
            dst_dict[cid] = Collectible(cid, dict(c.raw))
        self._populate_table()
        self.status_label.setText(
            f"已把 {_TIER_NAMES.get(src, src)} 的解锁数据同步到 {_TIER_NAMES.get(dst, dst)}（共 {len(dst_dict)} 项）"
        )

    # ------------------------------------------------------------------
    def _has_play_record(self, dst: int) -> bool:
        """目标难度是否已有游玩记录（best_runs 中存在对应 rank 的记录）。

        游戏只认可你实际完成过该难度一把后，该难度图鉴数据才会生效。
        """
        br = self._data.get("best_runs")
        if isinstance(br, dict):
            for r in br.values():
                if isinstance(r, dict) and r.get("rank") == float(dst):
                    return True
        return False

    # ------------------------------------------------------------------
    def _collect_edits(self) -> None:
        """把表格勾选状态写回 collectibles（未勾选的未获得项不新增到存档）。"""
        coll = self._current_collectibles()
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 0)
            if name_item is None:
                continue
            cid = name_item.data(Qt.UserRole) or name_item.text()
            silver_item = self.table.item(row, 1)
            gold_item = self.table.item(row, 2)
            silver = silver_item is not None and silver_item.checkState() == Qt.Checked
            gold = gold_item is not None and gold_item.checkState() == Qt.Checked
            c = coll.get(cid)
            if c is None:
                if not silver and not gold:
                    continue  # 未解锁，不新增到存档
                c = Collectible(cid, {"id": cid})
                coll[cid] = c
            c.silver_star = silver
            c.gold_star = gold

    def _recount_cached(self) -> None:
        """根据 collectibles_by_tier 重算 collectible_counts_cached。"""
        assert self._data is not None
        cached = []
        for tier_idx, tier in enumerate(self._tiers):
            g = s = d = 0
            for c in tier.values():
                d += 1
                if c.silver_star:
                    s += 1
                if c.gold_star:
                    g += 1
            cached.append({
                "excluding_current": {"gold_star": float(g), "discovered": float(d), "silver_star": float(s), "total": float(d)},
                "needs_refresh": False,
                "totals": {"gold_star": float(g), "discovered": float(d), "silver_star": float(s), "total": float(d)},
                "tier": float(tier_idx),
            })
        self._data["collectible_counts_cached"] = cached

    def _on_save(self) -> None:
        if self._data is None or self._current_file is None:
            QMessageBox.warning(self, "无法保存", "当前没有加载存档")
            return

        self._collect_edits()
        self._recount_cached()

        try:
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

    def reload(self) -> None:
        self._load()

    def refresh_display(self) -> None:
        """语言切换后刷新显示（不重读文件，保留未保存编辑）。"""
        self._populate_table()
