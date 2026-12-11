"""Model danych checklisty — jedno źródło prawdy: dane/sprzet.json (format v4).

Cztery wymiary wyboru listy:
  * Kraj      (Polska / Zagranica)        — warunek OGRANICZAJĄCY,
  * Noclegi   (kwatera / camping / dziko, wielokrotny wybór, suma) — DODAJĄ pozycje jak tagi (pozycja z zaznaczonym
    noclegiem wchodzi, gdy ten nocleg wybrano; pozycja bez noclegów nie zależy od noclegu),
  * Pora roku (Lato / Zima)               — warunek OGRANICZAJĄCY: pozycja „tylko lato/zima” wchodzi tylko w swojej porze,
    a tag (sport) niedostępny w danej porze (Baza.tagi_pory) jest wyszarzony i NIE dodaje pozycji,
  * Tagi = sporty (wielokrotny wybór, suma) — tag DODAJE pozycje.

Reguła widoczności pozycji (trzy warunki naraz):
  1. pozycja ma flagę „zawsze” ALBO którykolwiek z zaznaczonych tagów dostępnych w tej porze roku
     ALBO którykolwiek z zaznaczonych noclegów,
  2. pozycja nie jest „tylko zagranica” ALBO wybrano zagranicę,
  3. pozycja nie ma pory ALBO jej pora = wybrana pora roku.

Leki: zwykłe pozycje w kategorii „Leki” z flagą „zawsze”. Domyślna baza (instalator) jest bez nich —
każdy użytkownik wpisuje swoje w oknie bazy.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field, asdict
from pathlib import Path

WERSJA_FORMATU = 4

DOMYSLNE_TAGI = [
    "Rower", "Rower ultra", "Bieganie", "Bieganie ultra", "Triathlon ultra",
    "Wspinaczka", "Ferraty", "Góry wysokie i lodowce", "Skitury", "Pływanie",
    "Góry", "Morze", "Zawody", "Pozostałe",
]
DOMYSLNE_KRAJE = ["Polska", "Zagranica"]
DOMYSLNE_NOCLEGI = ["Kwatera / pensjonat", "Camping", "Dziko (namiot)"]
DOMYSLNE_PORY = ["Lato", "Zima"]
# tag -> pory roku, w których jest dostępny; tag spoza słownika = wszystkie pory
DOMYSLNE_TAGI_PORY = {
    "Triathlon ultra": ["Lato"], "Wspinaczka latem": ["Lato"], "Ferraty": ["Lato"], "Morze": ["Lato"],
    "Wspinaczka zimą": ["Zima"], "Skitury": ["Zima"],
}
KATEGORIA_LEKI = "Leki"
TAG_ZAWODY = "Zawody"

# v1: 11 „sportów” -> nazwy tagów v3
_V1_SPORT_NA_TAG = {
    0: "Bieganie",                 # Bieganie w górach
    1: "Rower",                    # Rower
    2: "Skitury",                  # Narty (skitury)
    3: "Pływanie",                 # Basen / open water
    4: "Wspinaczka",               # Wspinanie latem
    5: "Góry wysokie i lodowce",   # Wspinanie zimą
    6: "Rower",                    # Zawody rowerowe (Poland Bike)
    7: "Bieganie ultra",           # Zawody ultra - bieganie
    8: "Rower ultra",              # Zawody ultra - rower
    9: "Triathlon ultra",          # Zawody ultra - triathlon
    10: "Pozostałe",               # Multisport z rodziną
}
# v2: nazwy celów -> nazwy tagów v3 (cel „Góry wysokie” zlewa się z aktywnością)
_V2_CEL_NA_TAG = {"Góry": "Góry", "Góry wysokie": "Góry wysokie i lodowce", "Morze": "Morze"}


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "poz"


@dataclass(frozen=True)
class Wybor:
    """Parametry jednej listy na wyjazd."""
    tagi: frozenset[int] = frozenset()
    zagranica: bool = False
    noclegi: frozenset[int] = frozenset()
    pora: str = DOMYSLNE_PORY[0]                              # nazwa z Baza.pory

    @classmethod
    def z(cls, tagi=(), zagranica=False, noclegi=(), pora=DOMYSLNE_PORY[0]) -> "Wybor":
        if isinstance(noclegi, int): noclegi = (noclegi,)          # zgodność ze starym wywołaniem (jeden nocleg)
        return cls(frozenset(tagi), bool(zagranica), frozenset(noclegi), pora)

    def klucz(self) -> str:
        """Stabilny identyfikator zestawu parametrów (odhaczenia, localStorage)."""
        return (f"t{','.join(map(str, sorted(self.tagi)))}|z{int(self.zagranica)}"
                f"|n{','.join(map(str, sorted(self.noclegi)))}|p{slug(self.pora)}")

    def pusty(self) -> bool:
        return not self.tagi and not self.noclegi


@dataclass
class Pozycja:
    id: str
    kategoria: str
    nazwa: str
    uwaga: str = ""
    tagi: list[int] = field(default_factory=list)        # indeksy w Baza.tagi (tag dodający)
    zawsze: bool = False                                  # True = na każdej liście niezależnie od tagów
    tylko_zagranica: bool = False
    noclegi: list[int] = field(default_factory=list)     # indeksy w Baza.noclegi; [] = niezależna
    tylko_pora: str = ""                                  # "" = każda pora; inaczej nazwa z Baza.pory

    def pasuje_tag(self, w: Wybor) -> bool:
        """„Zawsze”, dowolny zaznaczony tag albo dowolny zaznaczony nocleg — wszystko SUMUJE się."""
        return self.zawsze or any(t in w.tagi for t in self.tagi) or any(n in w.noclegi for n in self.noclegi)

    def widoczna(self, w: Wybor) -> bool:
        """Uwaga: w.tagi powinny być już przefiltrowane przez porę roku (Baza.efektywny)."""
        return (self.pasuje_tag(w) and (not self.tylko_zagranica or w.zagranica)
                and (not self.tylko_pora or self.tylko_pora == w.pora))


@dataclass
class Baza:
    tagi: list[str] = field(default_factory=lambda: list(DOMYSLNE_TAGI))
    kraje: list[str] = field(default_factory=lambda: list(DOMYSLNE_KRAJE))
    noclegi: list[str] = field(default_factory=lambda: list(DOMYSLNE_NOCLEGI))
    pory: list[str] = field(default_factory=lambda: list(DOMYSLNE_PORY))          # stałe jak kraje
    tagi_pory: dict[str, list[str]] = field(default_factory=lambda: {k: list(v) for k, v in DOMYSLNE_TAGI_PORY.items()})
    kategorie: list[str] = field(default_factory=list)   # kolejność wyświetlania
    pozycje: list[Pozycja] = field(default_factory=list)

    # ---------- I/O ----------
    @classmethod
    def z_dict(cls, d: dict) -> "Baza":
        wersja = d.get("wersja", 1)
        if wersja == 1:
            d = migruj_v2(migruj_v1(d))
        elif wersja == 2:
            d = migruj_v3(migruj_v2(d))
        elif wersja == 3:
            d = migruj_v3(d)
        elif wersja != WERSJA_FORMATU:
            raise ValueError(f"Nieznana wersja formatu: {wersja}")
        b = cls(
            tagi=d["tagi"], kraje=d.get("kraje", list(DOMYSLNE_KRAJE)), noclegi=d["noclegi"],
            pory=d.get("pory", list(DOMYSLNE_PORY)),
            tagi_pory={k: list(v) for k, v in d.get("tagi_pory", {}).items() if k in d["tagi"]},
            kategorie=d.get("kategorie", []), pozycje=[Pozycja(**p) for p in d["pozycje"]],
        )
        b.uporzadkuj_kategorie()
        return b

    @classmethod
    def wczytaj(cls, sciezka: Path | str) -> "Baza":
        return cls.z_dict(json.loads(Path(sciezka).read_text(encoding="utf-8")))

    def do_dict(self) -> dict:
        self.uporzadkuj_kategorie()
        return {
            "wersja": WERSJA_FORMATU,
            "tagi": self.tagi, "kraje": self.kraje, "noclegi": self.noclegi,
            "pory": self.pory, "tagi_pory": {t: self.tagi_pory[t] for t in self.tagi if t in self.tagi_pory},
            "kategorie": self.kategorie,
            "pozycje": [asdict(p) for p in self.pozycje],
        }

    def zapisz(self, sciezka: Path | str) -> None:
        Path(sciezka).parent.mkdir(parents=True, exist_ok=True)
        Path(sciezka).write_text(json.dumps(self.do_dict(), ensure_ascii=False, indent=1), encoding="utf-8")

    # ---------- logika ----------
    def uporzadkuj_kategorie(self) -> None:
        """Kategorie użyte w pozycjach, których nie ma na liście, dopisuje na koniec."""
        for p in self.pozycje:
            if p.kategoria not in self.kategorie:
                self.kategorie.append(p.kategoria)

    def posortowana_wg_kategorii(self) -> bool:
        rz = {k: i for i, k in enumerate(self.kategorie)}
        klucze = [rz.get(p.kategoria, len(rz)) for p in self.pozycje]
        return all(a <= b for a, b in zip(klucze, klucze[1:]))

    def sortuj_wg_kategorii(self) -> int:
        """Przestawia pozycje tak, by kategorie szły blokami w kolejności Baza.kategorie; kolejność wewnątrz
        kategorii bez zmian (sort stabilny). Zwraca 0, gdy nic się nie zmieniło."""
        self.uporzadkuj_kategorie()
        rz = {k: i for i, k in enumerate(self.kategorie)}
        nowe = sorted(self.pozycje, key=lambda p: rz[p.kategoria])
        zmian = sum(1 for a, b in zip(self.pozycje, nowe) if a is not b)
        self.pozycje = nowe
        return zmian

    # ---------- pora roku ----------
    def pory_tagu(self, idx: int) -> list[str]:
        """Pory roku, w których tag jest dostępny (brak wpisu = wszystkie)."""
        return list(self.tagi_pory.get(self.tagi[idx], self.pory))

    def ustaw_pory_tagu(self, idx: int, pory: list[str]) -> None:
        """Co najmniej jedna pora; komplet pór = brak wpisu (tag bez ograniczeń)."""
        pory = [p for p in self.pory if p in pory]
        if not pory:
            raise ValueError("Tag musi być dostępny w co najmniej jednej porze roku.")
        if len(pory) == len(self.pory):
            self.tagi_pory.pop(self.tagi[idx], None)
        else:
            self.tagi_pory[self.tagi[idx]] = pory

    def tag_dostepny(self, idx: int, pora: str) -> bool:
        return pora in self.tagi_pory.get(self.tagi[idx], self.pory)

    def efektywny(self, w: Wybor) -> Wybor:
        """Wybór z odrzuconymi tagami niedostępnymi w wybranej porze roku (wyszarzone w oknie głównym)."""
        tagi = frozenset(i for i in w.tagi if i < len(self.tagi) and self.tag_dostepny(i, w.pora))
        return w if tagi == w.tagi else Wybor(tagi, w.zagranica, w.noclegi, w.pora)

    def widoczne(self, w: Wybor) -> list[Pozycja]:
        w = self.efektywny(w)
        return [p for p in self.pozycje if p.widoczna(w)]

    def wg_kategorii(self, pozycje: list[Pozycja]) -> list[tuple[str, list[Pozycja]]]:
        """Grupuje w kolejności Baza.kategorie, wewnątrz — kolejność z listy."""
        grupy: dict[str, list[Pozycja]] = {k: [] for k in self.kategorie}
        for p in pozycje:
            grupy.setdefault(p.kategoria, []).append(p)
        return [(k, v) for k, v in grupy.items() if v]

    def nazwy_tagow(self, w: Wybor) -> str:
        w = self.efektywny(w)
        return " + ".join(self.tagi[i] for i in sorted(w.tagi) if i < len(self.tagi))

    def opis_wyboru(self, w: Wybor, sep: str = " · ") -> str:
        """„Rower + Morze · Zagranica · Camping · Lato”."""
        kraj = self.kraje[1] if w.zagranica else self.kraje[0]
        nocleg = " + ".join(self.noclegi[i] for i in sorted(w.noclegi) if i < len(self.noclegi))
        return sep.join(x for x in (self.nazwy_tagow(w) or "bez tagów", kraj, nocleg, w.pora) if x)

    def tytul(self, w: Wybor, data) -> str:
        """Tytuł listy generowany automatycznie: {tagi} · {data}."""
        return f"{self.nazwy_tagow(w) or 'Lista'} · {data.isoformat()}"

    def nowe_id(self, nazwa: str) -> str:
        base = slug(nazwa)
        ids = {p.id for p in self.pozycje}
        if base not in ids:
            return base
        n = 2
        while f"{base}-{n}" in ids:
            n += 1
        return f"{base}-{n}"

    def dodaj(self, kategoria: str, nazwa: str, indeks: int | None = None, **kw) -> Pozycja:
        p = Pozycja(id=self.nowe_id(nazwa), kategoria=kategoria, nazwa=nazwa, **kw)
        if indeks is None or indeks >= len(self.pozycje):
            self.pozycje.append(p)
        else:
            self.pozycje.insert(indeks, p)
        self.uporzadkuj_kategorie()
        return p

    def liczniki_tagow(self) -> list[int]:
        return [sum(1 for p in self.pozycje if i in p.tagi) for i in range(len(self.tagi))]

    def szukaj_id(self, pid: str) -> Pozycja | None:
        return next((p for p in self.pozycje if p.id == pid), None)

    def szukaj(self, fragment: str) -> Pozycja | None:
        f = fragment.lower()
        return next((p for p in self.pozycje if f in p.nazwa.lower()), None)

    def bez_kategorii(self, kategoria: str) -> "Baza":
        """Kopia bazy bez pozycji jednej kategorii (domyślna baza do instalatora = bez leków).
        Sama kategoria zostaje na liście kolejności, żeby nowe leki odbiorcy trafiały w to samo miejsce."""
        d = self.do_dict()
        d["pozycje"] = [p for p in d["pozycje"] if p["kategoria"] != kategoria]
        return Baza.z_dict(json.loads(json.dumps(d)))

    # ---------- grupy (słowniki): tagi / noclegi / kategorie ----------
    # tagi i noclegi: pozycja trzyma INDEKSY (usunięcie przenumerowuje); kategorie: pozycja trzyma NAZWĘ
    # (zmiana nazwy przepisuje pozycje, usunąć można tylko pustą kategorię).
    GRUPY = ("tagi", "noclegi", "kategorie")

    def _sprawdz_grupe(self, grupa: str) -> list[str]:
        if grupa not in self.GRUPY:
            raise ValueError(f"Nieznana grupa: {grupa}")
        return getattr(self, grupa)

    def dodaj_tag(self, grupa: str, nazwa: str) -> int:
        lista = self._sprawdz_grupe(grupa)
        nazwa = nazwa.strip()
        if not nazwa or nazwa in lista:
            raise ValueError(f"Pusta albo powtórzona nazwa: „{nazwa}”")
        lista.append(nazwa)
        return len(lista) - 1

    def nazwij_tag(self, grupa: str, idx: int, nazwa: str) -> None:
        lista = self._sprawdz_grupe(grupa)
        nazwa = nazwa.strip()
        if not nazwa or (nazwa in lista and lista.index(nazwa) != idx):
            raise ValueError(f"Pusta albo powtórzona nazwa: „{nazwa}”")
        if grupa == "kategorie":
            stara = lista[idx]
            for p in self.pozycje:
                if p.kategoria == stara: p.kategoria = nazwa
        elif grupa == "tagi" and lista[idx] in self.tagi_pory:
            self.tagi_pory[nazwa] = self.tagi_pory.pop(lista[idx])
        lista[idx] = nazwa

    def uzycia_tagu(self, grupa: str, idx: int) -> int:
        lista = self._sprawdz_grupe(grupa)
        if grupa == "kategorie":
            return sum(1 for p in self.pozycje if p.kategoria == lista[idx])
        return sum(1 for p in self.pozycje if idx in getattr(p, grupa))

    def usun_tag(self, grupa: str, idx: int) -> None:
        """Usuwa tag i przenumerowuje indeksy w pozycjach. Nocleg: pozycja bez noclegów = niezależna.
        Kategoria: tylko pusta (bez pozycji) — inaczej ValueError."""
        lista = self._sprawdz_grupe(grupa)
        if grupa == "kategorie":
            n = self.uzycia_tagu(grupa, idx)
            if n:
                raise ValueError(f"Kategoria „{lista[idx]}” ma {n} pozycji — najpierw przenieś je albo usuń.")
            del lista[idx]
            return
        if grupa == "tagi": self.tagi_pory.pop(lista[idx], None)
        del lista[idx]
        for p in self.pozycje:
            stare = getattr(p, grupa)
            setattr(p, grupa, sorted(i if i < idx else i - 1 for i in stare if i != idx))

    def przesun_tag(self, grupa: str, idx: int, delta: int) -> int:
        lista = self._sprawdz_grupe(grupa)
        cel = idx + delta
        if not (0 <= idx < len(lista)) or not (0 <= cel < len(lista)):
            return idx
        lista[idx], lista[cel] = lista[cel], lista[idx]
        if grupa == "kategorie":
            return cel                       # pozycje trzymają nazwę, nie indeks
        zamiana = {idx: cel, cel: idx}
        for p in self.pozycje:
            setattr(p, grupa, sorted(zamiana.get(i, i) for i in getattr(p, grupa)))
        return cel


# ---------- migracje formatu ----------
def migruj_v1(d: dict) -> dict:
    """v1 (11 sportów) -> v2 (aktywności + cele + rodzaj). Czysto strukturalna."""
    if len(d.get("sporty", [])) != len(_V1_SPORT_NA_TAG):
        raise ValueError("Migracja v1: oczekiwano 11 sportów w pliku")
    akt_v2 = ["Rower", "Rower ultra", "Bieganie", "Bieganie ultra", "Wspinaczka", "Ferraty",
              "Góry wysokie i lodowce", "Pływanie", "Triathlon ultra", "Skitury", "Pozostałe"]
    pozycje = []
    for p in d["pozycje"]:
        akt = sorted({akt_v2.index(_V1_SPORT_NA_TAG[s]) for s in p.get("sporty", [])})
        pozycje.append({
            "id": p["id"], "kategoria": p["kategoria"], "nazwa": p["nazwa"], "uwaga": p.get("uwaga", ""),
            "aktywnosci": akt, "cele": [], "tylko_zagranica": bool(p.get("tylko_zagranica")),
            "zawody": False, "noclegi": list(p.get("noclegi", [])),
        })
    return {"wersja": 2, "aktywnosci": akt_v2, "cele": ["Góry", "Góry wysokie", "Morze"],
            "kraje": d.get("kraje", list(DOMYSLNE_KRAJE)), "rodzaje": ["Trening", "Zawody"],
            "noclegi": d["noclegi"], "kategorie": d.get("kategorie", []), "pozycje": pozycje}


def migruj_v2(d: dict) -> dict:
    """v2 (aktywności + cele + flaga zawody) -> v3 (jedna grupa tagów + flaga zawsze); dalej migruj_v3.
    Cele zlewają się z aktywnościami po nazwie (cel „Góry wysokie” -> tag „Góry wysokie i lodowce”).
    Pozycja „tylko zawody” dostaje WYŁĄCZNIE tag „Zawody” (inaczej wychodziłaby na każdy trening).
    Kategoria „Leki” dostaje flagę „zawsze”."""
    tagi = list(DOMYSLNE_TAGI)
    for n in d["aktywnosci"]:
        if n not in tagi: tagi.append(n)
    for n in d.get("cele", []):
        n = _V2_CEL_NA_TAG.get(n, n)
        if n not in tagi: tagi.append(n)
    idx = {n: i for i, n in enumerate(tagi)}
    pozycje = []
    for p in d["pozycje"]:
        if p.get("zawody"):
            t = {idx[TAG_ZAWODY]}
        else:
            t = {idx[d["aktywnosci"][i]] for i in p.get("aktywnosci", [])}
            t |= {idx[_V2_CEL_NA_TAG.get(d["cele"][i], d["cele"][i])] for i in p.get("cele", [])}
        pozycje.append({
            "id": p["id"], "kategoria": p["kategoria"], "nazwa": p["nazwa"], "uwaga": p.get("uwaga", ""),
            "tagi": sorted(t), "zawsze": p["kategoria"] == KATEGORIA_LEKI,
            "tylko_zagranica": bool(p.get("tylko_zagranica")), "noclegi": list(p.get("noclegi", [])),
        })
    return {"wersja": 3, "tagi": tagi, "kraje": d.get("kraje", list(DOMYSLNE_KRAJE)),
            "noclegi": d["noclegi"], "kategorie": d.get("kategorie", []), "pozycje": pozycje}


def migruj_v3(d: dict) -> dict:
    """v3 -> v4: dochodzi pora roku. Tagi dostają domyślne ograniczenia pór po nazwie (DOMYSLNE_TAGI_PORY),
    pozycje — brak ograniczenia („każda pora”)."""
    d = dict(d)
    d["wersja"] = WERSJA_FORMATU
    d["pory"] = list(DOMYSLNE_PORY)
    d["tagi_pory"] = {t: list(DOMYSLNE_TAGI_PORY[t]) for t in d["tagi"] if t in DOMYSLNE_TAGI_PORY}
    d["pozycje"] = [{**p, "tylko_pora": p.get("tylko_pora", "")} for p in d["pozycje"]]
    return d
