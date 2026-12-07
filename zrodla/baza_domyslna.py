"""Domyślna baza dystrybuowana OBOK programu: dane/sprzet.json BEZ kategorii „Leki” -> dist/sprzet.json.

Uruchamia build_exe.bat po PyInstallerze; instalator kopiuje ją do katalogu programu razem z Pakowanie.exe.
Odbiorca otwiera ją Ctrl+O, startuje z pustą listą leków i wpisuje swoje; leki autora zostają tylko u autora.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.model import KATEGORIA_LEKI, Baza  # noqa: E402


def main() -> None:
    b = Baza.wczytaj(ROOT / "dane" / "sprzet.json")
    d = b.bez_kategorii(KATEGORIA_LEKI)
    out = ROOT / "dist" / "sprzet.json"
    out.parent.mkdir(exist_ok=True)
    d.zapisz(out)
    print(f"{out}: {len(d.pozycje)} pozycji (usunięto {len(b.pozycje) - len(d.pozycje)} z kategorii „{KATEGORIA_LEKI}”)")


if __name__ == "__main__":
    main()
