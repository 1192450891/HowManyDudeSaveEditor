"""主窗口：QTabWidget 承载各期页面。"""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
)

import config
from ui.achievement_page import AchievementPage
from ui.collection_page import CollectionPage
from ui.info_page import InfoPage
from ui.run_page import RunPage


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("How Many Dudes 存档修改器")
        self.resize(1080, 760)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        # 第一期：进行中对局
        self.run_page = RunPage()
        self.tabs.addTab(self.run_page, "进行中对局")

        # 第二期：图鉴解锁 + 成就
        self.collection_page = CollectionPage()
        self.tabs.addTab(self.collection_page, "图鉴解锁")

        self.achievement_page = AchievementPage()
        self.tabs.addTab(self.achievement_page, "成就")

        # 说明页
        self.info_page = InfoPage()
        self.tabs.addTab(self.info_page, "说明")

        # 底部状态栏：打开存档位置 + 选择按钮 + 中英切换
        self.btn_open_dir = QPushButton("打开当前存档位置")
        self.btn_open_dir.setToolTip("在系统文件管理器中打开当前存档目录")
        self.btn_open_dir.clicked.connect(self._open_save_dir)
        self.statusBar().addPermanentWidget(self.btn_open_dir)

        self.btn_select_dir = QPushButton("选择存档目录…")
        self.btn_select_dir.setToolTip("手动选择包含 save_data.json / global.json 的存档目录")
        self.btn_select_dir.clicked.connect(self._select_save_dir)
        self.statusBar().addPermanentWidget(self.btn_select_dir)

        self.btn_reload = QPushButton("重新加载存档数据")
        self.btn_reload.setToolTip("从磁盘重新读取存档（未保存的修改将丢失）")
        self.btn_reload.clicked.connect(self._reload_save_data)
        self.statusBar().addPermanentWidget(self.btn_reload)

        self.lang_btn = QPushButton("English")
        self.lang_btn.setToolTip("一键切换中英文显示")
        self.lang_btn.clicked.connect(self._toggle_language)
        self.statusBar().addPermanentWidget(self.lang_btn)

        self.statusBar().showMessage("就绪")

    def _open_save_dir(self) -> None:
        """在系统文件管理器中打开当前存档目录。"""
        try:
            os.startfile(str(config.SAVE_DIR))
        except OSError as e:
            QMessageBox.warning(self, "无法打开", f"打开目录失败：{e}")

    def _reload_save_data(self) -> None:
        """从磁盘重新加载三个页面的存档数据（未保存的修改会丢失）。"""
        ret = QMessageBox.question(
            self, "重新加载存档",
            "将重新从磁盘加载存档数据，当前未保存的修改会丢失。确定继续？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if ret != QMessageBox.Yes:
            return
        self.run_page.reload()
        self.collection_page.reload()
        self.achievement_page.reload()
        self.statusBar().showMessage("已重新加载存档数据")

    def _select_save_dir(self) -> None:
        """手动选择存档目录并重新加载三个页面。"""
        start = str(config.SAVE_DIR)
        chosen = QFileDialog.getExistingDirectory(self, "选择存档目录", start)
        if not chosen:
            return
        p = Path(chosen).resolve()
        has_save = (p / "save_data.json").exists()
        has_global = (p / "global.json").exists()
        if not (has_save or has_global):
            ret = QMessageBox.question(
                self, "目录不是存档目录",
                "所选目录中未找到 save_data.json / global.json。\n确定继续使用该目录吗？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if ret != QMessageBox.Yes:
                return
        config.set_save_dir(p)
        config.persist_save_dir(p)
        self.run_page.reload()
        self.collection_page.reload()
        self.achievement_page.reload()
        self.statusBar().showMessage(f"已切换存档目录: {p}")

    def _toggle_language(self) -> None:
        """中英文显示一键切换，并刷新三个页面。"""
        if config.get_language() == "zh":
            config.set_language("en")
            self.lang_btn.setText("中文")
        else:
            config.set_language("zh")
            self.lang_btn.setText("English")
        self.run_page.refresh_display()
        self.collection_page.refresh_display()
        self.achievement_page.refresh_display()
        self.statusBar().showMessage("已切换为 " + ("English" if config.get_language() == "en" else "中文"))
