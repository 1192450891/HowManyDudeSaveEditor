"""第二期：成就页（global.json -> achievement_progress）。

界面结构：
- 表格：ID / progress / complete☑
- 批量按钮：全部完成 / 全部未完成 / 重置进度
- 保存：直接写回 global.json
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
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
from core.backup import make_backup, restore_latest
from core.models import Achievement, iter_achievements
from core.save_io import SaveIOError, load_json, save_json_atomic
from core.validators import validate_global_structure


class AchievementPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._data: dict | None = None
        self._current_file: Path | None = None
        self._achievements: list[Achievement] = []

        self._build_ui()
        self._load()

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        title = QLabel("成就")
        title.setObjectName("title")
        layout.addWidget(title)
        sub = QLabel("编辑 global.json 的 achievement_progress")
        sub.setObjectName("subtitle")
        layout.addWidget(sub)
        warn = QLabel("⚠ 强烈建议修改前先备份存档！")
        warn.setObjectName("warning")
        layout.addWidget(warn)

        # 搜索
        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("搜索:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入成就名称或 ID 过滤…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._populate_table)
        search_row.addWidget(self.search_edit, 1)
        layout.addLayout(search_row)

        # 表格
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["名称", "描述", "进度", "完成"])
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setStretchLastSection(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table, 1)

        # 批量按钮
        batch = QHBoxLayout()
        self.btn_all_done = QPushButton("全部完成")
        self.btn_all_undo = QPushButton("全部未完成")
        self.btn_reset_progress = QPushButton("重置进度为 0")
        self.btn_all_done.clicked.connect(lambda: self._batch(complete=True, reset=False))
        self.btn_all_undo.clicked.connect(lambda: self._batch(complete=False, reset=False))
        self.btn_reset_progress.clicked.connect(lambda: self._batch(complete=None, reset=True))
        batch.addWidget(self.btn_all_done)
        batch.addWidget(self.btn_all_undo)
        batch.addWidget(self.btn_reset_progress)
        batch.addStretch(1)
        layout.addLayout(batch)

        # 底部操作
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

        self._achievements = iter_achievements(self._data)
        self._populate_table()
        self.status_label.setText(f"已加载: {self._current_file.name}")

    def _populate_table(self) -> None:
        search = self.search_edit.text().strip().lower()
        self.table.setRowCount(0)
        for ach in sorted(self._achievements, key=lambda a: a.id):
            if search:
                zh_name = config.achievement_display(ach.id).lower()
                if search not in ach.id.lower() and search not in zh_name:
                    continue
            row = self.table.rowCount()
            self.table.insertRow(row)

            # 名称（显示中文，UserRole 存英文 id）
            name_item = QTableWidgetItem(config.achievement_display(ach.id))
            name_item.setData(Qt.UserRole, ach.id)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            # 高亮难度解锁成就
            if ach.id in ("tier2", "tier_3"):
                name_item.setText(f"{name_item.text()} ★")
                name_item.setForeground(Qt.darkYellow)
            self.table.setItem(row, 0, name_item)

            # 描述（只读）
            desc_item = QTableWidgetItem(config.achievement_description(ach.id))
            desc_item.setFlags(desc_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 1, desc_item)

            progress_item = QTableWidgetItem(f"{ach.progress:.0f}")
            self.table.setItem(row, 2, progress_item)

            done_item = QTableWidgetItem()
            done_item.setFlags(done_item.flags() | Qt.ItemIsUserCheckable)
            done_item.setCheckState(Qt.Checked if ach.complete else Qt.Unchecked)
            done_item.setData(Qt.UserRole, ach.id)
            self.table.setItem(row, 3, done_item)

    # ------------------------------------------------------------------
    def _batch(self, complete: bool | None, reset: bool) -> None:
        for ach in self._achievements:
            if reset:
                ach.progress = 0.0
            if complete is not None:
                ach.complete = complete
        self._populate_table()

    def _collect_edits(self) -> None:
        """写回 progress 与 complete。"""
        by_id = {a.id: a for a in self._achievements}
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 0)
            if name_item is None:
                continue
            aid = name_item.data(Qt.UserRole) or name_item.text().replace(" ★", "")
            ach = by_id.get(aid)
            if ach is None:
                continue
            progress_item = self.table.item(row, 2)
            done_item = self.table.item(row, 3)
            try:
                progress_val = float(progress_item.text())
            except (TypeError, ValueError):
                raise SaveIOError(f"成就 {aid}: 进度不是合法数字") from None
            ach.progress = progress_val
            if done_item is not None:
                ach.complete = done_item.checkState() == Qt.Checked

    def _on_save(self) -> None:
        if self._data is None or self._current_file is None:
            QMessageBox.warning(self, "无法保存", "当前没有加载存档")
            return
        try:
            self._collect_edits()
        except SaveIOError as e:
            QMessageBox.warning(self, "校验失败", str(e))
            return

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
