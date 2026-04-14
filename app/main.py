from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

from app.core.app_paths import get_runtime_profiles_dir
from app.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    base_dir = Path(__file__).resolve().parent
    bundled_profiles_dir = base_dir / "profiles"
    profiles_dir = get_runtime_profiles_dir(bundled_profiles_dir)
    icon_path = base_dir / "ui" / "assets" / "feather.svg"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow(str(profiles_dir))
    if icon_path.exists():
        window.setWindowIcon(QIcon(str(icon_path)))
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
