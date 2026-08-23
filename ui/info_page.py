"""说明页：简单介绍该修改器的功能与使用方法。"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

from ui.theme import BgPage

_INFO_HTML = """
<h2 style="color:#ffffff; margin:0;">How Many Dudes 存档修改器</h2>
<p style="color:#8a8a9a;">一个针对《How Many Dudes》本地存档的桌面修改工具。</p><p style="color:#9db4ff;">当前支持的游戏版本：<b style="color:#ffffff;">v1.0.12-rc.5</b></p><hr style="border:1px solid #3a3a4a;">

<h3 style="color:#d0d0e0;">功能页签</h3>
<p>
<b style="color:#9db4ff;">· 进行中对局</b> — 编辑当前进行中的对局（save_data.json）：
回合数、喂食状态，以及兄弟名单（职业 / 昏迷回合 / 数量）。<br>
<b style="color:#9db4ff;">· 图鉴解锁</b> — 编辑完整图集（global.json）的星级解锁：
显示官方全部 451 个收集项（职业兄弟、遗物、护身符），可为每项打上银星 / 金星，
未获得的项会以灰色显示，勾选星级后保存即可解锁。<br>
<b style="color:#9db4ff;">· 成就</b> — 编辑成就进度（achievement_progress）：
显示每个成就的中英文名称与描述，可修改进度数值与完成状态。
</p>

<h3 style="color:#d0d0e0;">使用方法</h3>
<p>
1. 程序启动时自动探测存档目录，也可点击底部状态栏的
<b style="color:#9db4ff;">「选择存档目录…」</b>手动切换（选择会被记住）。<br>
2. 在对应页签修改数据后，点击右下角<b style="color:#9db4ff;">「保存修改」</b>写回存档。<br>
3. 每次保存前会自动在 <i>Backup\\manual</i> 目录生成一份备份，
    可用「恢复最近备份」随时回退（保留最近 20 份）。
</p>

<h3 style="color:#d0d0e0;">小提示</h3>
<p>
· 右下角 <b style="color:#9db4ff;">English</b> 按钮可一键切换中英文显示。<br>
· 修改前请先关闭游戏，避免存档被游戏覆盖导致修改丢失。<br>
· 建议先用备份或复制存档测试，确认效果后再正式使用。
</p>

<h3 style="color:#d0d0e0;">开源项目</h3>
<p>
本工具是<b style="color:#9db4ff;">开源项目</b>，欢迎查看、使用与参与：<br>
<a style="color:#9db4ff;" href="https://github.com/1192450891/HowManyDudeSaveEditor">github.com/1192450891/HowManyDudeSaveEditor</a>
</p>

<h3 style="color:#d0d0e0;">免责声明</h3>
<p style="color:#c0c0c8;">
本工具是社区爱好者开发的开源项目，<b>非官方工具</b>，与游戏开发商无关。
修改本地存档可能影响游戏体验或造成数据异常，请<b style="color:#ff9999;">自行承担使用风险</b>。
强烈建议修改前先备份存档，并在充分了解后果的前提下使用。
</p>
"""


class InfoPage(BgPage):
    """说明页。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; }")

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(8, 8, 8, 8)

        label = QLabel(_INFO_HTML)
        label.setWordWrap(True)
        label.setTextFormat(Qt.RichText)
        label.setOpenExternalLinks(True)
        label.setStyleSheet(
            "background: rgba(20, 20, 34, 0.55);"
            "border: 1px solid #3a3a4a;"
            "border-radius: 8px;"
            "padding: 18px;"
            "color: #c8c8d8;"
        )
        content_layout.addWidget(label)
        content_layout.addStretch(1)

        scroll.setWidget(content)
        layout.addWidget(scroll)
