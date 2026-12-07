#!/usr/bin/env python3
"""Skladanie PWA z arkusza.

  python3 build_pwa.py

Czyta ../zrodla/checklista_wyjazdowa.xlsx (arkusz "Matryca"), wypluwa
../pwa/index.html z danymi wstrzyknietymi miedzy znaczniki DATA_START/DATA_END.
Szablon interfejsu: shell.html w tym samym katalogu.
"""
import json, re, unicodedata, datetime, pathlib
from openpyxl import load_workbook

HERE = pathlib.Path(__file__).parent
XLSX = HERE / "checklista_wyjazdowa.xlsx"
SHELL = HERE / "shell.html"
OUT = HERE.parent / "pwa" / "index.html"

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]

ws = load_workbook(XLSX)["Matryca"]
sports = [ws.cell(1, c).value for c in range(4, 15)]   # D..N
items, seen = [], {}
for r in range(2, ws.max_row + 1):
    poz = ws.cell(r, 2).value
    if not poz:
        continue
    sid = slug(poz)
    seen[sid] = seen.get(sid, 0) + 1
    if seen[sid] > 1:
        sid = f"{sid}-{seen[sid]}"
    items.append({
        "id": sid,
        "k": ws.cell(r, 1).value,
        "n": poz,
        "u": ws.cell(r, 3).value or "",
        "s": [i for i in range(11) if ws.cell(r, 4 + i).value == "x"],   # kolumny sportow
        "z": 1 if ws.cell(r, 15).value == "x" else 0,                    # tylko zagranica
        "g": [i for i in range(3) if ws.cell(r, 16 + i).value == "x"],   # kwatera/camping/dziko
    })

data = json.dumps({"sports": sports, "items": items}, ensure_ascii=False).replace("<", "\\u003c")
html = (SHELL.read_text()
        .replace("__DATA__", data)
        .replace("__VER__", datetime.date.today().isoformat()))
OUT.write_text(html)
print(f"{len(items)} pozycji -> {OUT}")
