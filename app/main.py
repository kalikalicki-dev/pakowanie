"""Start: python -m app.main  (albo uruchom.bat)."""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from .mainwindow import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Pakowanie")
    app.setOrganizationName("Altercraft")
    sciezka = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    w = MainWindow(sciezka)
    g = w.s.value("geometria")
    if g:
        w.restoreGeometry(g)
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
