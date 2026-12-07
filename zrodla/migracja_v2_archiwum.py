"""Jednorazowa migracja dane/sprzet.json v1 -> v2 + tagi semantyczne.

Uruchomienie (z katalogu głównego): python zrodla/migracja_v2.py
Strukturalną część (sport -> aktywność) robi app.model.migruj_v1; tu tylko to, czego
z v1 nie da się wyprowadzić automatycznie:
  * Ferraty  = pozycje Wspinaczki bez sprzętu czysto linowego,
  * Zawody   = pozycje typowo startowe (numer, pas, bandaż obowiązkowy),
  * Cele     = kilka pozycji zależnych od miejsca, nie od aktywności.
Skrypt jest idempotentny — na pliku v2 nic nie psuje.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.model import Baza  # noqa: E402

A = {n: i for i, n in enumerate(["Rower", "Rower ultra", "Bieganie", "Bieganie ultra", "Wspinaczka", "Ferraty",
                                   "Góry wysokie i lodowce", "Pływanie", "Triathlon ultra", "Skitury", "Pozostałe"])}
C = {"Góry": 0, "Góry wysokie": 1, "Morze": 2}

BEZ_FERRAT = ["Lina dynamiczna", "Lina statyczna", "Ekspresy", "Karabinki stalowe", "Reverso",
              "Przyrządy zaciskowe", "Magnezja", "Buty wspinaczkowe"]
ZAWODY = {  # fragment nazwy -> dodatkowe aktywności
    "Potwierdzenie zapisów": [A["Bieganie"]],
    "Numer startowy + mocowania": [A["Bieganie"]],
    "Pas biegowy": [A["Bieganie"]],
    "Bandaż elastyczny": [],
}
CELE = {
    "Alpenverein": [C["Góry"], C["Góry wysokie"]],
    "Krem z filtrem": [C["Góry wysokie"], C["Morze"]],
    "Środek na kleszcze": [C["Góry"]],
    "Kąpielówki": [C["Morze"]],
}


def main() -> None:
    plik = ROOT / "dane" / "sprzet.json"
    b = Baza.wczytaj(plik)
    log = []
    for p in b.pozycje:
        if A["Wspinaczka"] in p.aktywnosci and not any(f.lower() in p.nazwa.lower() for f in BEZ_FERRAT):
            if A["Ferraty"] not in p.aktywnosci:
                p.aktywnosci = sorted(set(p.aktywnosci) | {A["Ferraty"]}); log.append(f"ferraty   + {p.nazwa}")
        for frag, akt in ZAWODY.items():
            if frag.lower() in p.nazwa.lower() and not p.zawody:
                p.zawody = True; p.aktywnosci = sorted(set(p.aktywnosci) | set(akt)); log.append(f"zawody    + {p.nazwa}")
        for frag, cele in CELE.items():
            if frag.lower() in p.nazwa.lower() and not p.cele:
                p.cele = sorted(cele); log.append(f"cel       + {p.nazwa} -> {[b.cele[i] for i in cele]}")
    b.zapisz(plik)
    print("\n".join(log) or "bez zmian")
    print(f"zapisano {plik}: {len(b.pozycje)} pozycji, aktywności: {b.liczniki_aktywnosci()}")


if __name__ == "__main__":
    main()
