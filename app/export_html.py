"""Lista na konkretny wyjazd -> jeden statyczny plik HTML (na telefon / dowolne urządzenie).

Bez service workera, bez manifestu, bez edycji — tylko odhaczanie (localStorage,
klucz zależny od identyfikatora listy).
"""
from __future__ import annotations

import datetime
import hashlib
import html
import json
from pathlib import Path

from .model import Baza, Wybor, slug  # noqa: F401

slug_nazwy = slug   # używa mainwindow do nazw plików

SZABLON = """<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#12161C">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Pakowanie">
<title>__TYTUL__</title>
<style>
:root{--bg:#12161C;--panel:#1A2029;--panel2:#222A35;--line:#2E3844;--txt:#E8EDF2;--dim:#8A97A6;--acc:#EF7C00;--ok:#3FA45B}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0}
body{background:var(--bg);color:var(--txt);font:16px/1.35 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;font-variant-numeric:tabular-nums;padding-bottom:env(safe-area-inset-bottom)}
header{position:sticky;top:0;z-index:10;background:rgba(18,22,28,.94);backdrop-filter:blur(12px);border-bottom:1px solid var(--line);padding:calc(env(safe-area-inset-top) + 10px) 0 0}
.bar{display:flex;align-items:baseline;gap:10px;padding:0 14px 6px}
.bar h1{margin:0;font-size:19px;font-weight:650;letter-spacing:-.01em}
.bar .cnt{margin-left:auto;font-size:14px;color:var(--dim);white-space:nowrap}
.bar .cnt b{color:var(--acc);font-weight:650}
.sub{padding:0 14px 8px;font-size:13px;color:var(--dim)}
.sub span{display:inline-block;margin-right:10px}
.prog{height:3px;background:var(--panel2)}
.prog i{display:block;height:100%;background:var(--acc);width:0;transition:width .25s}
main{padding:6px 0 90px}
h2{margin:0;padding:20px 14px 6px;font-size:12.5px;font-weight:700;letter-spacing:.07em;color:var(--dim);text-transform:uppercase}
ul{list-style:none;margin:0;padding:0}
li{display:flex;align-items:flex-start;gap:12px;padding:13px 14px;border-bottom:1px solid var(--line);cursor:pointer}
li:active{background:var(--panel)}
.box{flex:0 0 22px;height:22px;margin-top:1px;border-radius:6px;border:1.5px solid var(--dim);display:flex;align-items:center;justify-content:center}
.box svg{width:14px;height:14px;display:none}
li.on .box{background:var(--ok);border-color:var(--ok)}
li.on .box svg{display:block}
.txt{flex:1;min-width:0}
.n{font-weight:500}
.u{font-size:13.5px;color:var(--dim);margin-top:2px}
li.on .n{color:var(--dim);text-decoration:line-through}
body.hide li.on{display:none}
footer{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:10px 14px calc(env(safe-area-inset-bottom) + 10px);background:rgba(18,22,28,.94);backdrop-filter:blur(12px);border-top:1px solid var(--line)}
button{flex:1;padding:11px 12px;border-radius:10px;border:1px solid var(--line);background:var(--panel);color:var(--txt);font:inherit;font-size:14.5px;font-weight:550}
button.acc{border-color:var(--acc);color:var(--acc)}
.ver{padding:16px 14px;font-size:12px;color:var(--dim);text-align:center}
</style>
</head>
<body>
<header>
  <div class="bar"><h1>__TYTUL__</h1><div class="cnt"><b id="done">0</b> / <span id="total">0</span></div></div>
  <div class="sub">__PARAMETRY__</div>
  <div class="prog"><i id="prog"></i></div>
</header>
<main id="main"></main>
<footer>
  <button id="hide">Ukryj odhaczone</button>
  <button id="reset" class="acc">Wyczyść odhaczenia</button>
</footer>
<div class="ver">wygenerowano __DATA__ · __N__ pozycji</div>
<script>
const KEY = "pakowanie:__KLUCZ__";
const DATA = __DANE__;
let st = {};
try { st = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch(e) { st = {}; }
function save(){ try { localStorage.setItem(KEY, JSON.stringify(st)); } catch(e){} }
const CHECK = '<svg viewBox="0 0 16 16"><path d="M3 8.5l3 3 7-7" fill="none" stroke="#12161C" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function render(){
  const m = document.getElementById("main"); m.innerHTML = "";
  let total = 0, done = 0;
  for (const [kat, items] of DATA) {
    const h = document.createElement("h2"); h.textContent = kat; m.appendChild(h);
    const ul = document.createElement("ul");
    for (const it of items) {
      total++;
      const li = document.createElement("li"); li.dataset.id = it.id;
      if (st[it.id]) { li.classList.add("on"); done++; }
      li.innerHTML = '<div class="box">' + CHECK + '</div><div class="txt"><div class="n"></div>' + (it.u ? '<div class="u"></div>' : '') + '</div>';
      li.querySelector(".n").textContent = it.n;
      if (it.u) li.querySelector(".u").textContent = it.u;
      li.onclick = () => { st[it.id] = !st[it.id]; if(!st[it.id]) delete st[it.id]; save(); render(); };
      ul.appendChild(li);
    }
    m.appendChild(ul);
  }
  document.getElementById("done").textContent = done;
  document.getElementById("total").textContent = total;
  document.getElementById("prog").style.width = total ? (100*done/total)+"%" : "0";
}
document.getElementById("reset").onclick = () => { if (confirm("Wyczyścić wszystkie odhaczenia?")) { st = {}; save(); render(); } };
document.getElementById("hide").onclick = (e) => { document.body.classList.toggle("hide"); e.target.textContent = document.body.classList.contains("hide") ? "Pokaż odhaczone" : "Ukryj odhaczone"; };
render();
</script>
</body>
</html>
"""


def generuj(baza: Baza, w: Wybor, data: datetime.date | None = None,
            bez_kategorii: str | None = None) -> tuple[str, int]:
    """Zwraca (html, liczba_pozycji). bez_kategorii — np. „Leki” przy publikacji na jawną stronę."""
    data = data or datetime.date.today()
    poz = [p for p in baza.widoczne(w) if p.kategoria != bez_kategorii]
    grupy = [(k, [{"id": p.id, "n": p.nazwa, "u": p.uwaga} for p in v]) for k, v in baza.wg_kategorii(poz)]
    dane = json.dumps(grupy, ensure_ascii=False).replace("<", "\\u003c")
    tytul = baza.tytul(w, data)
    parametry = "".join(f"<span>{html.escape(x)}</span>" for x in baza.opis_wyboru(w, sep="\x00").split("\x00"))
    # klucz localStorage: zestaw parametrów + data — nowa lista = czyste odhaczenia
    klucz = hashlib.sha1(f"{w.klucz()}|{data.isoformat()}".encode()).hexdigest()[:10]
    out = (SZABLON
           .replace("__TYTUL__", html.escape(tytul))
           .replace("__PARAMETRY__", parametry)
           .replace("__DATA__", data.isoformat())
           .replace("__N__", str(len(poz)))
           .replace("__KLUCZ__", klucz)
           .replace("__DANE__", dane))
    return out, len(poz)


def zapisz(baza: Baza, sciezka: Path | str, w: Wybor, **kw) -> int:
    html_, n = generuj(baza, w, **kw)
    Path(sciezka).write_text(html_, encoding="utf-8")
    return n
