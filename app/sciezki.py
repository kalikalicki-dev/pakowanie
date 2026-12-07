"""Ścieżki. Program i baza są ROZDZIELONE: baza (sprzet.json) to zwykły plik, który użytkownik otwiera (Ctrl+O)
i zapisuje (Ctrl+S / Zapisz jako…); program pamięta ostatnio otwartą i — opcjonalnie — wczytuje ją przy starcie.
Nic nie jest kopiowane do %APPDATA%; bez otwartej bazy program startuje pusty.

Z kodu:       zasoby (fonty) w <repo>/app, katalog programu = <repo>.
Zamrożony:    zasoby w sys._MEIPASS (onefile rozpakowuje się do %TEMP%), katalog programu = katalog z Pakowanie.exe.
Listy PDF/HTML: <katalog otwartej bazy>/listy (bez bazy: <katalog programu>/listy).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def zamrozony() -> bool:
    return bool(getattr(sys, "frozen", False))


def zasoby() -> Path:
    """Katalog z plikami dołączonymi do programu (fonty)."""
    return Path(getattr(sys, "_MEIPASS", ROOT))


def katalog_programu() -> Path:
    """Katalog, w którym leży Pakowanie.exe (zamrożony) albo repo (z kodu) — tu domyślnie szukamy/zapisujemy bazę."""
    return Path(sys.executable).resolve().parent if zamrozony() else ROOT


def katalog_list(baza: Path | None) -> Path:
    return (baza.parent if baza else katalog_programu()) / "listy"
