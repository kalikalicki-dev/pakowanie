# -*- mode: python ; coding: utf-8 -*-
# PyInstaller: python -m PyInstaller --noconfirm --clean pakowanie.spec  ->  dist/Pakowanie.exe (jeden plik)
# Do programu dołączamy tylko fonty (PDF). Baza sprzętu NIE jest w exe — leży obok jako dist/sprzet.json
# (robi ją zrodla/baza_domyslna.py = dane/sprzet.json bez kategorii „Leki”); użytkownik otwiera ją Ctrl+O.
a = Analysis(
    ["pakowanie.py"],
    pathex=["."],
    datas=[("app/fonts", "app/fonts")],
    hiddenimports=[],
    excludes=["tkinter", "PyQt6.QtQml", "PyQt6.QtQuick", "PyQt6.QtNetwork", "PyQt6.QtOpenGL", "PyQt6.QtPdf"],
    noarchive=False,
)
pyz = PYZ(a.pure)
# ONEFILE: jeden Pakowanie.exe z wszystkim w środku (przy starcie rozpakowuje się do %TEMP%\_MEIxxxx — stąd 2–4 s
# pierwszego uruchomienia). Bez COLLECT — nie powstaje katalog dist\Pakowanie.
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="Pakowanie",
    console=False,            # bez okna konsoli
    icon=None,                # tu można wskazać .ico
    upx=False,
    strip=False,
)
