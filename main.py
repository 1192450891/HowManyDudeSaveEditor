"""程序入口：启动 How Many Dudes 存档修改器 GUI。"""
from __future__ import annotations

import ctypes
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

import config
from ui.main_window import MainWindow
from ui.theme import apply_theme

# 图标素材（任务栏 / 窗口标题栏；打包后位于 exe 内 res/ 下）
_ICON_PATH = str(config.resource_path("res/Icon.png"))


def _set_app_user_model_id(app_id: str) -> None:
    """在 Windows 上为进程设置显式 AppUserModelID。

    通过 python.exe 运行时，任务栏按钮图标默认取自 python.exe；
    设置该 ID 后，任务栏才会使用 QApplication 设置的窗口图标。
    """
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


def main() -> int:
    _set_app_user_model_id("HMD.SaveEditor")
    app = QApplication(sys.argv)
    app.setApplicationName("HMD Save Editor")
    app.setWindowIcon(QIcon(_ICON_PATH))
    apply_theme(app)

    window = MainWindow()
    window.setWindowIcon(QIcon(_ICON_PATH))
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
