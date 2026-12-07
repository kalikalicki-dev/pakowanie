"""Lista na wyjazd -> PDF z interaktywnymi checkboxami (AcroForm).

Format strony dobrany pod ekran telefonu (70 x 148 mm): przy „dopasuj do szerokości”
tekst ma na iPhonie ok. 11 pt bez zoomowania. Checkboxy są polami formularza — w aplikacji
Pliki na iOS (i w każdej przeglądarce PDF z obsługą formularzy) można je odhaczać palcem,
a stan zapisuje się w pliku. Fonty DejaVu Sans (polskie znaki) osadzone w PDF.
"""
from __future__ import annotations

import datetime
from pathlib import Path

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from .model import Baza, Wybor
from .sciezki import zasoby

FONTY = zasoby() / "app" / "fonts"
FONT, FONT_B = "DejaVuSans", "DejaVuSans-Bold"

# --- układ (punkty) ---
SZER, WYS = 70 * mm, 148 * mm
MARG = 5 * mm
BOX = 11                    # bok checkboxa
ROZM, ROZM_UW, ROZM_KAT, ROZM_H1 = 10.5, 8.5, 9, 14
INTERLINIA = 1.28
ODSTEP_POZ = 4              # pod pozycją
AKCENT, SZARY, LINIA = HexColor("#EF7C00"), HexColor("#6B7683"), HexColor("#D5DAE0")

_fonty_gotowe = False


def _fonty() -> None:
    global _fonty_gotowe
    if _fonty_gotowe:
        return
    pdfmetrics.registerFont(TTFont(FONT, str(FONTY / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_B, str(FONTY / "DejaVuSans-Bold.ttf")))
    _fonty_gotowe = True


class _Strona:
    """Kursor pionowy + łamanie stron."""

    def __init__(self, c: canvas.Canvas):
        self.c = c
        self.y = WYS - MARG
        self.nr = 1

    def potrzebuje(self, h: float) -> None:
        if self.y - h < MARG + 4 * mm:
            self._stopka()
            self.c.showPage()
            self.nr += 1
            self.y = WYS - MARG

    def _stopka(self) -> None:
        self.c.setFont(FONT, 7); self.c.setFillColor(SZARY)
        self.c.drawRightString(SZER - MARG, MARG - 1 * mm, str(self.nr))


def generuj(baza: Baza, sciezka: Path | str, w: Wybor, data: datetime.date | None = None,
            bez_kategorii: str | None = None) -> int:
    """Zapisuje PDF; zwraca liczbę pozycji."""
    _fonty()
    data = data or datetime.date.today()
    poz = [p for p in baza.widoczne(w) if p.kategoria != bez_kategorii]
    grupy = baza.wg_kategorii(poz)
    tytul = baza.nazwy_tagow(w) or "Lista"
    opis = baza.opis_wyboru(w)

    c = canvas.Canvas(str(sciezka), pagesize=(SZER, WYS))
    c.setTitle(tytul); c.setAuthor("Pakowanie"); c.setSubject(opis)
    s = _Strona(c)
    szer_tekst = SZER - 2 * MARG
    szer_poz = szer_tekst - BOX - 6

    # --- nagłówek ---
    c.setFillColor(black); c.setFont(FONT_B, ROZM_H1)
    for linia in simpleSplit(tytul, FONT_B, ROZM_H1, szer_tekst):
        s.y -= ROZM_H1 * 1.15; c.drawString(MARG, s.y, linia)
    c.setFont(FONT, ROZM_UW); c.setFillColor(SZARY)
    s.y -= ROZM_UW * 0.3
    for linia in simpleSplit(opis, FONT, ROZM_UW, szer_tekst):
        s.y -= ROZM_UW * 1.35; c.drawString(MARG, s.y, linia)
    s.y -= ROZM_UW * 1.35
    c.drawString(MARG, s.y, f"{len(poz)} pozycji · {data.isoformat()}")
    s.y -= 3 * mm
    c.setStrokeColor(AKCENT); c.setLineWidth(1.2); c.line(MARG, s.y, SZER - MARG, s.y)
    s.y -= 2 * mm

    # --- kategorie i pozycje ---
    for kat, items in grupy:
        h_kat = ROZM_KAT * 1.3 + 3 * mm
        # kategoria nie może zostać sama na dole strony: liczymy ją razem z pierwszą pozycją
        s.potrzebuje(h_kat + ROZM * INTERLINIA + ODSTEP_POZ + 2 * mm)
        s.y -= 4 * mm
        c.setFont(FONT_B, ROZM_KAT); c.setFillColor(AKCENT)
        c.drawString(MARG, s.y, f"{kat.upper()}  ({len(items)})")
        s.y -= 2.2 * mm
        c.setStrokeColor(LINIA); c.setLineWidth(0.5); c.line(MARG, s.y, SZER - MARG, s.y)
        s.y -= 1.5 * mm

        for p in items:
            linie_n = simpleSplit(p.nazwa, FONT, ROZM, szer_poz)
            linie_u = simpleSplit(p.uwaga, FONT, ROZM_UW, szer_poz) if p.uwaga else []
            h = len(linie_n) * ROZM * INTERLINIA + len(linie_u) * ROZM_UW * INTERLINIA + ODSTEP_POZ
            s.potrzebuje(h)
            gora = s.y
            # checkbox wyrównany do pierwszej linii nazwy
            c.acroForm.checkbox(
                name=f"p_{p.id}", x=MARG, y=gora - BOX - 1, size=BOX,
                buttonStyle="check", borderWidth=1, borderColor=HexColor("#8A97A6"),
                fillColor=white, textColor=HexColor("#1F8F3A"), forceBorder=True,
                tooltip=p.nazwa,
            )
            x = MARG + BOX + 6
            c.setFillColor(black); c.setFont(FONT, ROZM)
            for linia in linie_n:
                s.y -= ROZM * INTERLINIA; c.drawString(x, s.y + ROZM * (INTERLINIA - 1) * 0.5, linia)
            c.setFillColor(SZARY); c.setFont(FONT, ROZM_UW)
            for linia in linie_u:
                s.y -= ROZM_UW * INTERLINIA; c.drawString(x, s.y + ROZM_UW * (INTERLINIA - 1) * 0.5, linia)
            s.y -= ODSTEP_POZ
            c.setStrokeColor(LINIA); c.setLineWidth(0.3)
            c.line(x, s.y + 1, SZER - MARG, s.y + 1)

    s._stopka()
    c.showPage()
    c.save()
    return len(poz)
