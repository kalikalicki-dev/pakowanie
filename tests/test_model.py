"""Niezmienniki modelu — niezależne od konkretnej zawartości dane/sprzet.json (baza żyje, liczby kontrolne nie).
build_exe.bat odpala te testy przed budową exe."""
import datetime
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.model import DOMYSLNE_TAGI_PORY, KATEGORIA_LEKI, TAG_ZAWODY, Baza, Wybor, migruj_v1, migruj_v2, migruj_v3  # noqa: E402

DANE = ROOT / "dane" / "sprzet.json"
DANE_V1 = ROOT / "zrodla" / "sprzet_v1.json"
DANE_V2 = ROOT / "zrodla" / "sprzet_v2.json"


@pytest.fixture(scope="module")
def baza():
    return Baza.wczytaj(DANE)


def wyb(baza, tagi=(), zagr=False, noclegi=(), pora="Lato") -> Wybor:
    T = {n: i for i, n in enumerate(baza.tagi)}
    return Wybor.z([T[t] for t in tagi], zagr, noclegi, pora)


def oczek(baza, tagi=(), zagr=False, noclegi=(), pora="Lato") -> set[str]:
    """Reguła widoczności policzona „ręcznie”, niezależnie od Baza.widoczne — wzorzec dla testów."""
    T = {n: i for i, n in enumerate(baza.tagi)}
    t = {T[x] for x in tagi if baza.tag_dostepny(T[x], pora)}
    return {p.id for p in baza.pozycje
            if (p.zawsze or t & set(p.tagi) or set(noclegi) & set(p.noclegi))
            and (zagr or not p.tylko_zagranica) and (not p.tylko_pora or p.tylko_pora == pora)}


def ids(baza, *a, **k) -> set[str]:
    return {p.id for p in baza.widoczne(wyb(baza, *a, **k))}


# ---------- reguła widoczności ----------
def test_pusty_wybor_to_tylko_zawsze(baza):
    assert ids(baza) == {p.id for p in baza.pozycje if p.zawsze and not p.tylko_zagranica}


def test_sam_nocleg_dodaje(baza):
    """Bez tagów wchodzą pozycje „zawsze” i pozycje z wybranym noclegiem (nocleg sumuje się jak tag)."""
    for n in range(len(baza.noclegi)):
        assert ids(baza, [], False, [n]) == oczek(baza, [], False, [n])


def test_noclegi_sumuja_sie(baza):
    """Kilka noclegów naraz (dziko + pierwsza noc w hotelu) = suma list pojedynczych noclegów."""
    N = range(len(baza.noclegi))
    for a in N:
        for b in N:
            assert ids(baza, [], False, [a, b]) == ids(baza, [], False, [a]) | ids(baza, [], False, [b])
    assert ids(baza, [baza.tagi[0]], False, list(N)) == ids(baza, [baza.tagi[0]]) | ids(baza, [], False, list(N))


def test_tagi_sumuja_sie(baza):
    """lista(A ∪ B) = lista(A) ∪ lista(B) — dla każdej pary tagów."""
    t = baza.tagi
    for a in t:
        for b in t:
            assert ids(baza, [a, b]) == ids(baza, [a]) | ids(baza, [b])


def test_nocleg_sumuje_sie(baza):
    """Nocleg działa jak tag: lista(tagi, nocleg) = lista(tagi, bez noclegu) ∪ lista(sam nocleg)."""
    for n in range(len(baza.noclegi)):
        for tag in baza.tagi:
            for pora in baza.pory:
                assert ids(baza, [tag], False, [n], pora) == oczek(baza, [tag], False, [n], pora)


def test_pora_roku(baza):
    """Tag niedostępny w porze nie dodaje nic; pozycja „tylko zima” wchodzi tylko zimą; reguła = wzorzec ręczny."""
    for tag in baza.tagi:
        for pora in baza.pory:
            assert ids(baza, [tag], pora=pora) == oczek(baza, [tag], pora=pora)
            if not baza.tag_dostepny(baza.tagi.index(tag), pora):
                assert ids(baza, [tag], pora=pora) == ids(baza, pora=pora)        # jak bez tagu
    assert not baza.tag_dostepny(baza.tagi.index("Skitury"), "Lato") and baza.tag_dostepny(baza.tagi.index("Skitury"), "Zima")
    assert baza.tag_dostepny(baza.tagi.index("Bieganie"), "Lato") and baza.tag_dostepny(baza.tagi.index("Bieganie"), "Zima")
    zima = [p.id for p in baza.pozycje if p.tylko_pora == "Zima"]
    assert zima and baza.szukaj("Miniraczki").id in zima
    lato_b, zima_b = ids(baza, ["Bieganie"], pora="Lato"), ids(baza, ["Bieganie"], pora="Zima")
    assert zima_b > lato_b and zima_b - lato_b == {i for i in zima if baza.tagi.index("Bieganie") in baza.szukaj_id(i).tagi}
    assert baza.efektywny(wyb(baza, ["Skitury", "Bieganie"], pora="Lato")).tagi == {baza.tagi.index("Bieganie")}
    for p in baza.pozycje:
        assert p.tylko_pora in ("", *baza.pory), p.nazwa


def test_pory_tagu_grupy():
    b = Baza.wczytaj(DANE)
    i = b.tagi.index("Skitury"); assert b.pory_tagu(i) == ["Zima"]
    b.ustaw_pory_tagu(i, ["Zima", "Lato"]); assert "Skitury" not in b.tagi_pory and b.pory_tagu(i) == b.pory
    with pytest.raises(ValueError):
        b.ustaw_pory_tagu(i, [])
    b.ustaw_pory_tagu(i, ["Zima"]); b.nazwij_tag("tagi", i, "Skitouring"); assert b.tagi_pory == {**b.tagi_pory, "Skitouring": ["Zima"]} and "Skitury" not in b.tagi_pory
    b.usun_tag("tagi", i); assert "Skitouring" not in b.tagi_pory
    d = b.do_dict(); assert set(d["tagi_pory"]) <= set(d["tagi"])


def test_zagranica_tylko_doklada(baza):
    for tag in baza.tagi:
        for n in range(len(baza.noclegi)):
            for pora in baza.pory:
                pl, zagr = ids(baza, [tag], False, [n], pora), ids(baza, [tag], True, [n], pora)
                assert zagr >= pl
    tylko_zagr = {p.id for p in baza.pozycje if p.tylko_zagranica}
    assert not (ids(baza, list(baza.tagi), False, 0) & tylko_zagr)


def test_kazda_pozycja_moze_wyjsc_na_liste(baza):
    """Sierota = ani tag, ani nocleg, ani „zawsze” — nigdy nie trafi na listę; to błąd danych."""
    for p in baza.pozycje:
        assert p.tagi or p.zawsze or p.noclegi, f"pozycja nigdy nie wyjdzie na listę: {p.nazwa}"


def test_zawsze_bez_tagow(baza):
    """„Zawsze” wyklucza tagi (okno bazy czyści je przy zaznaczeniu) — w danych też ma być czysto."""
    for p in baza.pozycje:
        if p.zawsze:
            assert not p.tagi, f"{p.nazwa}: „zawsze” razem z tagami"


# ---------- leki / baza domyślna ----------
@pytest.fixture
def baza_z_lekiem():
    """Baza autora jest bez leków — do testów kategorii „Leki” dokładamy jedną pozycję testową."""
    b = Baza.wczytaj(DANE)
    b.dodaj(KATEGORIA_LEKI, "Lek testowy", zawsze=True)
    return b


def test_leki_zawsze(baza_z_lekiem):
    baza = baza_z_lekiem
    leki = [p for p in baza.pozycje if p.kategoria == KATEGORIA_LEKI]
    assert leki and all(p.zawsze and not p.tagi for p in leki)
    for tag in baza.tagi:
        grupy = dict(baza.wg_kategorii(baza.widoczne(wyb(baza, [tag]))))
        assert KATEGORIA_LEKI in grupy and len(grupy[KATEGORIA_LEKI]) == len(leki)


def test_baza_domyslna_bez_lekow(baza_z_lekiem):
    baza = baza_z_lekiem
    n = len(baza.pozycje); n_leki = sum(p.kategoria == KATEGORIA_LEKI for p in baza.pozycje)
    d = baza.bez_kategorii(KATEGORIA_LEKI)
    assert len(d.pozycje) == n - n_leki and n_leki > 0
    assert not [p for p in d.pozycje if p.kategoria == KATEGORIA_LEKI]
    assert KATEGORIA_LEKI in d.kategorie                # miejsce na leki odbiorcy zostaje
    assert d.tagi == baza.tagi and d.noclegi == baza.noclegi and d.kategorie == baza.kategorie
    assert len(baza.pozycje) == n                       # oryginał nietknięty


# ---------- struktura danych ----------
def test_tytul_i_klucz(baza):
    a, b = baza.tagi[0], baza.tagi[-1]
    w = wyb(baza, [b, a], True, [2, 0])
    assert baza.tytul(w, datetime.date(2026, 9, 18)) == f"{a} + {b} · 2026-09-18"
    assert baza.opis_wyboru(w) == f"{a} + {b} · Zagranica · {baza.noclegi[0]} + {baza.noclegi[2]} · Lato"
    assert baza.opis_wyboru(wyb(baza, [a], pora="Zima")) == f"{a} · Polska · Zima"
    assert Wybor.z([3, 1], True, [2, 0]) == Wybor.z([1, 3], True, [0, 2])
    assert Wybor.z([3, 1], True, [2, 0]).klucz() == "t1,3|z1|n0,2|plato"
    assert Wybor.z([3], False, [], "Zima").klucz() == "t3|z0|n|pzima"
    assert Wybor.z([], False, 1) == Wybor.z([], False, [1])           # stare wywołanie z jednym noclegiem
    assert Wybor().pusty() and not w.pusty() and not Wybor.z([], False, [1]).pusty()


def test_unikalne_id(baza):
    ids_ = [p.id for p in baza.pozycje]
    assert len(ids_) == len(set(ids_))


def test_slowniki_bez_duplikatow(baza):
    for grupa in Baza.GRUPY:
        lista = getattr(baza, grupa)
        assert len(lista) == len(set(lista)) and all(n.strip() == n and n for n in lista), grupa


def test_indeksy_w_zakresie(baza):
    for p in baza.pozycje:
        assert all(0 <= i < len(baza.tagi) for i in p.tagi), p.nazwa
        assert all(0 <= i < len(baza.noclegi) for i in p.noclegi), p.nazwa
        assert p.tagi == sorted(set(p.tagi)) and p.noclegi == sorted(set(p.noclegi)), p.nazwa
        assert p.kategoria in baza.kategorie


def test_roundtrip(tmp_path, baza):
    out = tmp_path / "x.json"
    baza.zapisz(out)
    b2 = Baza.wczytaj(out)
    assert [p.__dict__ for p in b2.pozycje] == [p.__dict__ for p in baza.pozycje]
    assert b2.tagi == baza.tagi and b2.noclegi == baza.noclegi and b2.kategorie == baza.kategorie
    assert b2.tagi_pory == baza.tagi_pory and b2.pory == baza.pory
    assert json.loads(out.read_text(encoding="utf-8"))["wersja"] == 4


def test_dodaj_nadaje_unikalne_id():
    b = Baza.wczytaj(DANE)
    n = len(b.pozycje)
    p1 = b.dodaj("Odzież", "Czapka")
    p2 = b.dodaj("Odzież", "Czapka")
    assert p1.id != p2.id and len(b.pozycje) == n + 2


# ---------- grupy (słowniki): tagi / noclegi / kategorie ----------
def test_grupy_dodaj_przesun_usun():
    b = Baza.wczytaj(DANE)
    m = b.tagi.index("Morze")
    poz = next(p for p in b.pozycje if m in p.tagi)          # dowolna pozycja „morska”
    n_tagow = len(poz.tagi)
    i = b.dodaj_tag("tagi", "Pustynia"); assert i == len(b.tagi) - 1 and b.uzycia_tagu("tagi", i) == 0
    with pytest.raises(ValueError):
        b.dodaj_tag("tagi", "Morze")
    poz.tagi.append(i); poz.tagi.sort()
    nowy = b.przesun_tag("tagi", i, -1); assert nowy == i - 1 and b.tagi[nowy] == "Pustynia"
    assert nowy in poz.tagi and b.tagi.index("Morze") in poz.tagi and len(poz.tagi) == n_tagow + 1   # oba przenumerowane spójnie
    b.usun_tag("tagi", nowy)
    assert "Pustynia" not in b.tagi and b.tagi.index("Morze") in poz.tagi and len(poz.tagi) == n_tagow
    b.nazwij_tag("tagi", b.tagi.index("Morze"), "Morze i jeziora"); assert "Morze i jeziora" in b.tagi
    with pytest.raises(ValueError):
        b.nazwij_tag("tagi", 0, b.tagi[1])
    with pytest.raises(ValueError):
        b.dodaj_tag("kraje", "Mars")                       # kraje to flaga, nie słownik


def test_usun_tag_przenumerowuje():
    b = Baza.wczytaj(DANE)
    n_przed = b.liczniki_tagow()
    b.usun_tag("tagi", 0)
    assert b.liczniki_tagow() == n_przed[1:]
    assert all(all(0 <= i < len(b.tagi) for i in p.tagi) for p in b.pozycje)


def test_usun_nocleg():
    b = Baza.wczytaj(DANE)
    namiot = b.szukaj("Namiot"); assert namiot.noclegi == [1, 2]
    b.usun_tag("noclegi", 1)                                # Camping
    assert b.noclegi == ["Kwatera / pensjonat", "Dziko (namiot)"] and namiot.noclegi == [1]


def test_kategorie_jako_grupa():
    b = Baza.wczytaj(DANE)
    n0 = len(b.kategorie)
    i = b.dodaj_tag("kategorie", "Testowa"); assert b.kategorie[-1] == "Testowa" and b.uzycia_tagu("kategorie", i) == 0
    j = b.przesun_tag("kategorie", i, -1); assert j == i - 1 and b.kategorie[j] == "Testowa"
    k = b.kategorie.index("Elektronika"); u = b.uzycia_tagu("kategorie", k); assert u > 0
    b.nazwij_tag("kategorie", k, "Elektro")
    assert sum(p.kategoria == "Elektro" for p in b.pozycje) == u and not any(p.kategoria == "Elektronika" for p in b.pozycje)
    with pytest.raises(ValueError):
        b.usun_tag("kategorie", k)                          # niepusta
    b.usun_tag("kategorie", j)                              # pusta — OK
    assert len(b.kategorie) == n0 and "Testowa" not in b.kategorie


def test_sortuj_wg_kategorii():
    b = Baza.wczytaj(DANE)
    ids_ = sorted(p.id for p in b.pozycje); kat = list(b.kategorie)
    b.pozycje.insert(3, b.pozycje.pop(-1)); b.pozycje.insert(50, b.pozycje.pop(7))   # bałagan
    assert b.sortuj_wg_kategorii() > 0
    rz = {k: i for i, k in enumerate(b.kategorie)}
    assert all(rz[x.kategoria] <= rz[y.kategoria] for x, y in zip(b.pozycje, b.pozycje[1:]))
    assert b.kategorie == kat and sorted(p.id for p in b.pozycje) == ids_
    assert b.sortuj_wg_kategorii() == 0                      # idempotentne
    assert b.posortowana_wg_kategorii()
    b.pozycje.insert(0, b.pozycje.pop(-1)); assert not b.posortowana_wg_kategorii()


# ---------- migracje ----------
@pytest.mark.skipif(not DANE_V1.exists(), reason="brak archiwalnego pliku v1")
def test_migracja_v1():
    b = Baza.wczytaj(DANE_V1)
    assert b.pozycje and all(p.zawsze == (p.kategoria == KATEGORIA_LEKI) for p in b.pozycje)
    assert all(all(0 <= i < len(b.tagi) for i in p.tagi) for p in b.pozycje)


@pytest.mark.skipif(not DANE_V2.exists(), reason="brak archiwalnego pliku v2")
def test_migracja_v2():
    b = Baza.wczytaj(DANE_V2)
    assert b.szukaj("Pas biegowy") is not None
    assert b.tagi.index("Góry wysokie i lodowce") in b.szukaj("Krem z filtrem").tagi   # cel „Góry wysokie” zlany
    assert "Góry wysokie" not in b.tagi


def test_migruj_v1_odrzuca_zla_liczbe_sportow():
    with pytest.raises(ValueError):
        migruj_v1({"wersja": 1, "sporty": ["a", "b"], "noclegi": [], "pozycje": []})


def test_migruj_v2_nowa_aktywnosc_doklejona():
    d = {"wersja": 2, "aktywnosci": ["Rower", "Kajak"], "cele": ["Morze"], "noclegi": ["Kwatera"], "kategorie": [],
         "pozycje": [{"id": "a", "kategoria": "X", "nazwa": "Wiosło", "aktywnosci": [1], "cele": [0], "zawody": False},
                     {"id": "b", "kategoria": "X", "nazwa": "Numer", "aktywnosci": [0], "cele": [], "zawody": True}]}
    v3 = migruj_v2(d)
    t = v3["tagi"]; assert t[:14] == Baza().tagi and t[14] == "Kajak"
    assert v3["pozycje"][0]["tagi"] == sorted([t.index("Kajak"), t.index("Morze")])
    assert v3["pozycje"][1]["tagi"] == [t.index(TAG_ZAWODY)]
    v4 = migruj_v3(v3)
    assert v4["wersja"] == 4 and v4["pory"] == ["Lato", "Zima"] and all(p["tylko_pora"] == "" for p in v4["pozycje"])
    assert v4["tagi_pory"] == {k: v for k, v in DOMYSLNE_TAGI_PORY.items() if k in t}
    b = Baza.z_dict(v3); assert b.tagi_pory["Skitury"] == ["Zima"]      # v3 czytany wprost też migruje
