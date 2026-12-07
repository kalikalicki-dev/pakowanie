"""Eksport do xlsx: arkusz „Matryca” (cała baza) + „Lista” (bieżący wyjazd, kolumna OK do druku).

Arkusz jest wyjściem, nie źródłem — źródłem jest dane/sprzet.json.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .model import Baza

ORANGE = "EF7C00"
GREY = "F2F2F2"
_thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)
HDR_FONT = Font(name="Arial", size=9, bold=True, color="FFFFFF")
HDR_FILL = PatternFill("solid", fgColor=ORANGE)
CELL_FONT = Font(name="Arial", size=10)


def _hdr(ws, row, col, text, rotate=False):
    c = ws.cell(row=row, column=col, value=text)
    c.font, c.fill, c.border = HDR_FONT, HDR_FILL, BORDER
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True,
                            text_rotation=90 if rotate else 0)
    return c


def eksportuj(baza: Baza, sciezka: Path | str, sport: int, zagranica: bool, nocleg: int) -> None:
    wb = Workbook()

    # ---------- MATRYCA ----------
    ws = wb.active
    ws.title = "Matryca"
    naglowki = ["Kategoria", "Pozycja", "Uwagi"] + baza.sporty + ["Tylko zagranica"] + baza.noclegi
    for c, t in enumerate(naglowki, 1):
        _hdr(ws, 1, c, t, rotate=c > 3)
    ws.row_dimensions[1].height = 110
    for r, p in enumerate(baza.pozycje, 2):
        vals = [p.kategoria, p.nazwa, p.uwaga]
        vals += ["x" if i in p.sporty else "" for i in range(len(baza.sporty))]
        vals += ["x" if p.tylko_zagranica else ""]
        vals += ["x" if i in p.noclegi else "" for i in range(len(baza.noclegi))]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.font, cell.border = CELL_FONT, BORDER
            if c > 3:
                cell.alignment = Alignment(horizontal="center")
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(naglowki))}{len(baza.pozycje) + 1}"
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 46
    ws.column_dimensions["C"].width = 32
    for c in range(4, len(naglowki) + 1):
        ws.column_dimensions[get_column_letter(c)].width = 4.2

    # ---------- LISTA ----------
    ls = wb.create_sheet("Lista")
    kraj = baza.kraje[1] if zagranica else baza.kraje[0]
    ls["A1"] = "LISTA PAKOWANIA"
    ls["A1"].font = Font(name="Arial", size=14, bold=True, color=ORANGE)
    ls["A2"] = f"{baza.sporty[sport]}  ·  {kraj}  ·  {baza.noclegi[nocleg]}"
    ls["A2"].font = Font(name="Arial", size=11, bold=True)
    for c, t in enumerate(["OK", "Kategoria", "Pozycja", "Uwagi"], 1):
        _hdr(ls, 4, c, t)
    r = 5
    for kat, poz in baza.wg_kategorii(baza.widoczne(sport, zagranica, nocleg)):
        for p in poz:
            ls.cell(row=r, column=1).fill = PatternFill("solid", fgColor=GREY)
            ls.cell(row=r, column=2, value=kat)
            ls.cell(row=r, column=3, value=p.nazwa)
            ls.cell(row=r, column=4, value=p.uwaga).font = Font(name="Arial", size=9, italic=True, color="808080")
            for c in range(1, 5):
                ls.cell(row=r, column=c).border = BORDER
                if c in (2, 3):
                    ls.cell(row=r, column=c).font = CELL_FONT
            r += 1
    ls["C2"] = f"pozycji: {r - 5}"
    ls["C2"].font = Font(name="Arial", size=10, italic=True)
    ls.freeze_panes = "A5"
    ls.print_title_rows = "4:4"
    for col, w in zip("ABCD", (5, 24, 46, 32)):
        ls.column_dimensions[col].width = w

    wb.save(sciezka)
