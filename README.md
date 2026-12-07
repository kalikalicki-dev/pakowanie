# Pakowanie — checklista wyjazdowa (v3)

Lista sprzętu na wyjazdy sportowe: pozycje × tagi (aktywności, cele, zawody — jedna grupa, suma) + dwa warunki
ograniczające (kraj, nocleg). Cała obsługa na PC (aplikacja PyQt6, dwie zakładki: **Wybór** i **Lista**).
Na telefon idzie **jedna statyczna lista na konkretny wyjazd**: PDF z klikalnymi checkboxami (iPhone → aplikacja Pliki)
albo jeden plik HTML (Android / PC). Przenosisz ją sam (AirDrop, mail, dysk). Tytuł listy generuje się sam: `{tagi} · {data}`.
Publikacja na GitHub Pages została usunięta (09/2026) — stara strona https://kalikalicki-dev.github.io/pakowanie/ nie jest już aktualizowana.

## Struktura

```
app/                  aplikacja desktop (PyQt6)
  main.py               start: python -m app.main  (albo pakowanie.py / uruchom.bat)
  mainwindow.py         okno główne (zakładki Wybór / Lista), okno „Baza sprzętu”, dialog Grupy
  widgety.py            delegaty, stan odhaczeń (Odhaczenia)
  table_model.py        model matrycy (checkboxy) + filtr szukaj/tylko z listy
  model.py              dane (Baza, Pozycja, Wybor), reguła widoczności, słowniki tagów, migracje v1/v2 -> v3
  sciezki.py            ścieżki: katalog programu (repo / obok exe), fonty, katalog list obok bazy
  export_html.py        lista na wyjazd -> jeden plik HTML (telefon)
  export_pdf.py         lista na wyjazd -> PDF 70x148 mm z checkboxami AcroForm (reportlab)
  fonts/                DejaVu Sans osadzane w PDF
dane/sprzet.json      ŹRÓDŁO PRAWDY — baza sprzętu (format v3), razem z lekami autora (kategoria „Leki”, flaga „zawsze”)
dane/odhaczenia.json  stan odhaczeń list pakowanych z PC (per zestaw tagów|kraj|nocleg); można kasować
listy/                domyślne miejsce zapisu list (PDF/HTML) — lista_<data>_<tagi>.pdf
pwa/                  archiwum starej PWA i ostatniej opublikowanej listy — nieużywane
tests/test_model.py   niezmienniki modelu (reguła widoczności, słowniki, migracje) — pytest; build_exe.bat wymaga zielonych testów
zrodla/               baza_domyslna.py (dist\sprzet.json bez leków) + archiwum: sprzet_v1/v2.json, leki_stare.json, publish_archiwum.py, stary xlsx
pakowanie.py          launcher dla PyInstallera
pakowanie.spec        PyInstaller (onefile) -> dist\Pakowanie.exe
instalator.iss        Inno Setup 6 -> dist\Pakowanie-setup-2.0.exe
build_exe.bat         buduje exe + instalator (patrz „Instalator Windows”)
uruchom.bat           start z kodu na Windows
```

## Instalacja i start (z kodu)

```bat
pip install -r requirements.txt
uruchom.bat            :: albo: python -m app.main
```

Wymagania: Python 3.10+, PyQt6, reportlab (PDF).

## Instalator Windows

```bat
build_exe.bat
```

1. `pip install pyinstaller`, `pytest`, `PyInstaller pakowanie.spec` → **`dist\Pakowanie.exe`** — jeden plik z programem
   (onefile; przy starcie rozpakowuje się do `%TEMP%`, stąd 2–4 s pierwszego uruchomienia), potem `zrodla\baza_domyslna.py`
   → **`dist\sprzet.json`** = baza **bez leków**. Program i baza są rozdzielone: obie rzeczy kopiuje się razem gdziekolwiek,
   bazę otwiera się w programie (Ctrl+O).
2. Jeżeli jest zainstalowany [Inno Setup 6](https://jrsoftware.org/isdl.php) (darmowy) → dodatkowo
   **`dist\Pakowanie-setup-2.0.exe`**: instaluje do `%LocalAppData%\Programs\Pakowanie` bez uprawnień admina,
   skrót w menu Start i (opcjonalnie) na pulpicie, odinstalowanie z Ustawień Windows.

Instalator kładzie `sprzet.json` obok exe tylko, gdy go tam jeszcze nie ma (nie nadpisze edytowanej bazy) i nie kasuje
go przy odinstalowaniu. Program startuje **pusty**; Plik → „Przy starcie wczytuj ostatnią bazę” (domyślnie włączone)
otwiera ostatnio używany plik. `odhaczenia.json` i `listy\` powstają obok otwartej bazy. Nic nie idzie do `%APPDATA%`. PyInstaller trzeba uruchomić na Windows (exe buduje się na docelowej platformie).
Ikonę `.ico` można wskazać w `pakowanie.spec` (`icon=`).

## Obsługa

### Plik

Nowa (pusta) baza — przejmuje słowniki (tagi, noclegi, kategorie) bieżącej; Otwórz (Ctrl+O); Zapisz (Ctrl+S — bez pliku
pyta gdzie); Zapisz jako (Ctrl+Shift+S — odhaczenia jadą razem z bazą); „Przy starcie wczytuj ostatnią bazę”.

### Zakładka „Wybór”

| wymiar | wybór | działanie |
|---|---|---|
| **Tagi** | wiele (checkboxy, 2 kolumny) | DODAJĄ: pozycja wchodzi, gdy ma dowolny zaznaczony tag. Rower + Morze = sprzęt rowerowy ∪ „morski” |
| **Kraj** | jeden (radio) | OGRANICZA: pozycje „tylko zagranica” wchodzą tylko przy Zagranica |
| **Noclegi** | wiele (checkboxy) | DODAJĄ jak tagi: pozycja z zaznaczonym noclegiem wchodzi, gdy którykolwiek z jej noclegów wybrano; pusta lista = niezależna od noclegu |

Tagi domyślne (14): Rower, Rower ultra, Bieganie, Bieganie ultra, Triathlon ultra, Wspinaczka, Ferraty,
Góry wysokie i lodowce, Skitury, Pływanie, Góry, Morze, **Zawody**, Pozostałe. „Zawody” to zwykły tag — pozycje startowe
(numer ×2, pas biegowy, bandaż elastyczny, gwizdek) mają **tylko** ten tag, więc nie wychodzą na trening.
Pozycje z flagą **„zawsze”** (leki) są na każdej liście niezależnie od tagów. Bez żadnego tagu lista = tylko „zawsze”;
eksport odmawia. `Ctrl+0` odznacza wszystko. Wybór jest pamiętany między uruchomieniami (po nazwach tagów).

Pod wyborem podsumowanie (`N pozycji w K kategoriach` + tytuł) i przyciski: **Zapisz PDF… (Ctrl+P)**,
**Zapisz HTML… (Ctrl+E)**, **Baza sprzętu… (Ctrl+B)**, **Grupy… (Ctrl+G)**.

- **PDF (Ctrl+P)** — 70×148 mm, checkboxy = pola formularza. **Na iPhonie: zapisać do aplikacji Pliki i otwierać
  stamtąd** — odhaczanie palcem, stan zapisuje się w pliku. Podgląd załącznika w Mailu jest tylko do odczytu.
- **HTML (Ctrl+E)** — jeden plik do otwarcia w przeglądarce (Android, PC); odhaczenia w localStorage przeglądarki.
  Domyślnie `listy/lista_<data>_<tagi>.html`.

### Zakładka „Lista”

Lista dokładnie tak, jak trafi na telefon: kategorie → pozycje, uwaga szarym pod nazwą; w nazwie zakładki liczba pozycji.
Kratka przy pozycji = odhaczone (przy kategorii = cała kategoria); odhaczone są przekreślone, „Ukryj odhaczone” (Ctrl+H)
chowa je, „Wyczyść” zeruje. Stan w `dane/odhaczenia.json` z kluczem `tagi|kraj|noclegi` — inny zestaw tagów = inna lista.
Ten stan NIE trafia do HTML/PDF (telefon startuje od zera; w HTML klucz localStorage zależy od parametrów + daty
generowania, więc nowa lista = czyste odhaczenia). Dwuklik na tekście otwiera pozycję w oknie bazy.

### Okno „Baza sprzętu” (osobne, szerokie) — Ctrl+B

Matryca: wiersz = pozycja, kolumny (nagłówki pionowe): tagi, `Zawsze` = zawsze na liście (zaznaczenie czyści tagi
i odwrotnie), `Zagranica` = tylko zagranica, noclegi (puste = niezależna). Dwuklik edytuje tekst, kategoria z listy rozwijanej (można wpisać
nową). `Ctrl+N` dodaje pozycję pod zaznaczoną (kopiuje kategorię i tagi), `Del` usuwa, `Ctrl+↑/↓` przesuwa.
Baza jest zawsze ułożona blokami wg kolejności kategorii (Grupy → Kategorie): po dodaniu pozycji, zmianie jej kategorii
i po przestawieniu kategorii sortuje się sama (kolejność wewnątrz kategorii bez zmian), a `Ctrl+↑/↓` działa tylko wewnątrz
kategorii. `Ctrl+S` zapisuje JSON. Pomarańczowe wiersze = trafią na bieżącą listę, niebieskie = „zawsze”.
„Tylko pozycje z bieżącej listy” zawęża tabelę. Podgląd w zakładce Lista odświeża się na żywo.

**Leki** = zwykłe pozycje w kategorii „Leki” z zaznaczonym `Zawsze` — dodaje się je tu jak każdy sprzęt (Ctrl+N na
istniejącym leku kopiuje flagę). W bazie autora są jego leki; w bazie z instalatora kategoria jest pusta.

### Grupy (słowniki) — Ctrl+G

Trzy zakładki: **Tagi / Noclegi / Kategorie**. Dodaj…, Usuń, ▲▼, zmiana nazwy dwuklikiem. Kategorie: kolejność =
kolejność sekcji na liście, zmiana nazwy przepisuje wszystkie pozycje, usunąć można tylko pustą kategorię. Usunięcie tagu zdejmuje go ze wszystkich
pozycji i przenumerowuje indeksy (nieodwracalne po `Ctrl+S`); usunięty nocleg może zrobić z pozycji „niezależną od
noclegu”. Kraj (Polska/Zagranica) jest stały. Po zmianach matryca i checkboxy przebudowują się same.

## Model danych (`dane/sprzet.json`, wersja 3)

```json
{"wersja": 3,
 "tagi": ["Rower","Rower ultra","Bieganie","Bieganie ultra","Triathlon ultra","Wspinaczka","Ferraty",
          "Góry wysokie i lodowce","Skitury","Pływanie","Góry","Morze","Zawody","Pozostałe"],
 "kraje": ["Polska","Zagranica"],
 "noclegi": ["Kwatera / pensjonat","Camping","Dziko (namiot)"],
 "kategorie": ["Dokumenty i formalności", "..."],
 "pozycje": [{"id":"pas-biegowy","kategoria":"Bieganie","nazwa":"Pas biegowy","uwaga":"",
              "tagi":[12],"zawsze":false,"tylko_zagranica":false,"noclegi":[]},
             {"id":"lek-przykladowy","kategoria":"Leki","nazwa":"Lek przykładowy","uwaga":"",
              "tagi":[],"zawsze":true,"tylko_zagranica":false,"noclegi":[]}]}
```

Kolejność `pozycje` = kolejność na liście; `kategorie` = kolejność sekcji. `id` służy do localStorage na telefonie —
nie zmieniać ręcznie.

Reguła widoczności — dwa warunki naraz:
- pozycja ma flagę `zawsze` **albo** którykolwiek z zaznaczonych tagów **albo** którykolwiek z zaznaczonych noclegów (wszystko sumuje się),
- nie jest „tylko zagranica” albo wybrano Zagranica.

Pliki v1 (11 „sportów”) i v2 (aktywności + cele + rodzaj) program czyta i migruje w locie (`model.migruj_v1/_v2`);
zapis idzie jako v3. Cel „Góry wysokie” z v2 zlał się z tagiem „Góry wysokie i lodowce”; pozycje „tylko zawody” dostały
wyłącznie tag „Zawody”. Archiwum: `zrodla/sprzet_v1.json`, `zrodla/sprzet_v2.json`.

## Kontrola po zmianach — `python -m pytest tests`

Liczby z bazy autora (4 leki „zawsze” wchodzą do każdej):

| tagi | kraj / nocleg | pozycji |
|---|---|---|
| Góry wysokie i lodowce | zagranica / dziko | 95 |
| Góry wysokie i lodowce | Polska / kwatera | 78 |
| Pływanie | Polska / kwatera | 34 |
| Rower + Pływanie + Morze | zagranica / camping | 80 |
| Rower + Pływanie + Morze + Zawody | zagranica / camping | 85 |
| Bieganie ultra → + Zawody | Polska / kwatera | 55 → 60 |
| Morze | Polska / kwatera | 6 |
| Zawody | Polska / kwatera | 9 |
| (nic) | — | 4 |

Po świadomej zmianie danych zaktualizować liczby w `tests/test_model.py` i tutaj.

## Pułapki

- **Plik HTML na iPhonie**: z aplikacji Pliki otwiera się w Quick Look — bez localStorage, odhaczenia nie przetrwają.
  Na iPhone'a: PDF; plik HTML działa normalnie na Androidzie i na PC.
- Leki są w bazie — przy wysyłaniu komuś PDF/HTML pamiętać, że kategoria „Leki” jest w pliku.
- Tag „Ferraty” powstał automatycznie jako kopia „Wspinaczka” bez sprzętu czysto linowego (liny, ekspresy, karabinki
  stalowe, Reverso, przyrządy zaciskowe, magnezja, buty wspinaczkowe) — do przejrzenia w matrycy.
- Tagi „Góry” (Alpenverein, środek na kleszcze) i „Morze” (krem SPF, kąpielówki) mają na start po 2 pozycje — reszta
  bazy jest sterowana aktywnościami; tagować nimi to, co zależy od miejsca, nie od sportu.
- Gwizdek: tylko „Góry wysokie i lodowce” + „Zawody” (nie ma go na skiturach ani na ferratach — świadoma decyzja 09/2026).

## Do zrobienia

- Przejrzeć tag „Ferraty” i tag „Zawody” w matrycy (folia NRC, elektrolity — obowiązkowe na ultra, zostały jako ogólne).
- Rozważyć powrót butów podejściowych (usunięte na rzecz kroksów).
