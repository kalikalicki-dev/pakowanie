# Pakowanie — checklista wyjazdowa (v4)

Lista sprzętu na wyjazdy sportowe: pozycje × sporty (tagi, suma) + noclegi (suma) + dwa warunki ograniczające
(kraj, pora roku). Cała obsługa na PC (aplikacja PyQt6, dwie zakładki: **Wybór** i **Lista**).
Na telefon idzie **jedna statyczna lista na konkretny wyjazd**: PDF z klikalnymi checkboxami (iPhone → aplikacja Pliki)
albo jeden plik HTML (Android / PC). Przenosisz ją sam (AirDrop, mail, dysk). Tytuł listy generuje się sam: `{tagi} · {data}`.

Od 12/2026 jest też **aplikacja mobilna** (`index.html` w korzeniu): ta sama logika v4 w przeglądarce, baza pobierana
z `dane/sprzet.json` na GitHubie (⟳ w nagłówku), odhaczenia w telefonie. Działa jako PWA
(https://kalikalicki-dev.github.io/pakowanie/ — iPhone: Safari ▸ Udostępnij ▸ „Do ekranu początkowego”) i jako natywna
apka iOS/Android przez Capacitor — patrz `mobile/README.md`. Edycja bazy nadal tylko na PC; `git push` = nowa baza w telefonie.

## Struktura

```
app/                  aplikacja desktop (PyQt6)
  main.py               start: python -m app.main  (albo pakowanie.py / uruchom.bat)
  mainwindow.py         okno główne (zakładki Wybór / Lista), okno „Baza sprzętu”, dialog Grupy
  widgety.py            delegaty, stan odhaczeń (Odhaczenia)
  table_model.py        model matrycy (checkboxy) + filtr szukaj/tylko z listy
  model.py              dane (Baza, Pozycja, Wybor), reguła widoczności, słowniki tagów, pory roku, migracje v1/v2/v3 -> v4
  sciezki.py            ścieżki: katalog programu (repo / obok exe), fonty, katalog list obok bazy
  export_html.py        lista na wyjazd -> jeden plik HTML (telefon)
  export_pdf.py         lista na wyjazd -> PDF 70x148 mm z checkboxami AcroForm (reportlab)
  fonts/                DejaVu Sans osadzane w PDF
dane/sprzet.json      ŹRÓDŁO PRAWDY — baza sprzętu (format v4); kategoria „Leki” pusta (każdy wpisuje swoje)
dane/odhaczenia.json  stan odhaczeń list pakowanych z PC (per zestaw tagów|kraj|noclegi|pora); można kasować
listy/                domyślne miejsce zapisu list (PDF/HTML) — lista_<data>_<tagi>.pdf
index.html            aplikacja mobilna / PWA (+ manifest.webmanifest, sw.js, icon-*.png) — logika v4 w JS, 1:1 z model.py
mobile/               opakowanie Capacitor (iOS / Android): package.json, capacitor.config.json, kopiuj.mjs; instrukcja w mobile/README.md
pwa/                  archiwum starej PWA (v1) — nieużywane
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

Kolejność w oknie, z góry na dół:

| wymiar | wybór | działanie |
|---|---|---|
| **Kraj** | jeden (radio) | OGRANICZA: pozycje „tylko zagranica” wchodzą tylko przy Zagranica |
| **Noclegi** | wiele (checkboxy) | DODAJĄ jak sporty: pozycja z zaznaczonym noclegiem wchodzi, gdy którykolwiek z jej noclegów wybrano; pusta lista = niezależna od noclegu |
| **Pora roku** | jeden (radio: Lato / Zima) | OGRANICZA dwojako: (1) sporty niedostępne w tej porze są **wyszarzone** i nie dodają pozycji, nawet gdy zostały zaznaczone; (2) pozycje „tylko lato” / „tylko zima” wchodzą tylko w swojej porze |
| **Sport** (tagi) | wiele (checkboxy, 2 kolumny) | DODAJĄ: pozycja wchodzi, gdy ma dowolny zaznaczony sport. Rower + Morze = sprzęt rowerowy ∪ „morski” |

Sporty w bazie (12): Rower, Rower ultra, Bieganie, Bieganie ultra, Triathlon ultra (lato), Wspinaczka latem (lato),
Wspinaczka zimą (zima), Ferraty (lato), Góry wysokie i lodowce, Skitury (zima), Pływanie, Morze (lato). Sport bez dopisku jest
dostępny w obu porach; pory sportu zmienia się w Grupy → Sporty. Dwie logiki pory roku, celowo obie:

- **ten sam sport, inny sezon = ten sam zestaw plus dodatki** (bieganie: zimą dochodzą kurtka, rękawiczki, czapka,
  miniraczki) → jeden sport dostępny w obu porach + pozycje z flagą „tylko zima”;
- **inny sezon = inny sprzęt** (wspinaczka) → dwa osobne sporty, każdy dostępny w jednej porze;
- góry wysokie i lodowce: jeden sport w obu porach, bez pozycji sezonowych — i tak pakuje się zimowo.

Pozycje z flagą **„zawsze”** (leki) są na każdej liście niezależnie od sportów. Bez żadnego sportu lista = tylko „zawsze”;
eksport odmawia. `Ctrl+0` odznacza wszystko. Wybór jest pamiętany między uruchomieniami (po nazwach sportów).

Pod wyborem podsumowanie (`N pozycji w K kategoriach` + tytuł) i przyciski: **Zapisz PDF… (Ctrl+P)**,
**Zapisz HTML… (Ctrl+E)**, **Baza sprzętu… (Ctrl+B)**, **Grupy… (Ctrl+G)**.

- **PDF (Ctrl+P)** — 70×148 mm, checkboxy = pola formularza. **Na iPhonie: zapisać do aplikacji Pliki i otwierać
  stamtąd** — odhaczanie palcem, stan zapisuje się w pliku. Podgląd załącznika w Mailu jest tylko do odczytu.
- **HTML (Ctrl+E)** — jeden plik do otwarcia w przeglądarce (Android, PC); odhaczenia w localStorage przeglądarki.
  Domyślnie `listy/lista_<data>_<tagi>.html`.

### Zakładka „Lista”

Lista dokładnie tak, jak trafi na telefon: kategorie → pozycje, uwaga szarym pod nazwą; w nazwie zakładki liczba pozycji.
Kratka przy pozycji = odhaczone (przy kategorii = cała kategoria); odhaczone są przekreślone, „Ukryj odhaczone” (Ctrl+H)
chowa je, „Wyczyść” zeruje. Stan w `dane/odhaczenia.json` z kluczem `tagi|kraj|noclegi|pora` — inny zestaw = inna lista.
Ten stan NIE trafia do HTML/PDF (telefon startuje od zera; w HTML klucz localStorage zależy od parametrów + daty
generowania, więc nowa lista = czyste odhaczenia). Dwuklik na tekście otwiera pozycję w oknie bazy.

### Okno „Baza sprzętu” (osobne, szerokie) — Ctrl+B

Matryca: wiersz = pozycja, kolumny (nagłówki pionowe): sporty, `Zawsze` = zawsze na liście (zaznaczenie czyści tagi
i odwrotnie), `Zagranica` = tylko zagranica, `Tylko lato` / `Tylko zima` = pozycja wchodzi wyłącznie w tej porze (jedna
naraz; bez zaznaczenia = w każdej), noclegi (puste = niezależna). Dwuklik edytuje tekst, kategoria z listy rozwijanej (można wpisać
nową). `Ctrl+N` dodaje pozycję pod zaznaczoną (kopiuje kategorię i tagi), `Del` usuwa, `Ctrl+↑/↓` przesuwa.
Baza jest zawsze ułożona blokami wg kolejności kategorii (Grupy → Kategorie): po dodaniu pozycji, zmianie jej kategorii
i po przestawieniu kategorii sortuje się sama (kolejność wewnątrz kategorii bez zmian), a `Ctrl+↑/↓` działa tylko wewnątrz
kategorii. `Ctrl+S` zapisuje JSON. Pomarańczowe wiersze = trafią na bieżącą listę, niebieskie = „zawsze”.
„Tylko pozycje z bieżącej listy” zawęża tabelę. Podgląd w zakładce Lista odświeża się na żywo.

**Leki** = zwykłe pozycje w kategorii „Leki” z zaznaczonym `Zawsze` — dodaje się je tu jak każdy sprzęt (Ctrl+N na
istniejącym leku kopiuje flagę). W bazie autora są jego leki; w bazie z instalatora kategoria jest pusta.

### Grupy (słowniki) — Ctrl+G

Trzy zakładki: **Sporty (tagi) / Noclegi / Kategorie**. Dodaj…, Usuń, ▲▼, zmiana nazwy dwuklikiem. Pod listą sportów
checkboxy **Lato / Zima** = pory, w których zaznaczony sport jest dostępny (co najmniej jedna; sporty ograniczone
sezonowo są na liście na niebiesko). Kategorie: kolejność =
kolejność sekcji na liście, zmiana nazwy przepisuje wszystkie pozycje, usunąć można tylko pustą kategorię. Usunięcie tagu zdejmuje go ze wszystkich
pozycji i przenumerowuje indeksy (nieodwracalne po `Ctrl+S`); usunięty nocleg może zrobić z pozycji „niezależną od
noclegu”. Kraj (Polska/Zagranica) i pora roku (Lato/Zima) są stałe. Po zmianach matryca i checkboxy przebudowują się same.

## Model danych (`dane/sprzet.json`, wersja 4)

```json
{"wersja": 4,
 "tagi": ["Rower","Rower ultra","Bieganie","Bieganie ultra","Triathlon ultra","Wspinaczka latem","Wspinaczka zimą",
          "Ferraty","Góry wysokie i lodowce","Skitury","Pływanie","Morze"],
 "kraje": ["Polska","Zagranica"],
 "noclegi": ["Kwatera / pensjonat","Camping","Dziko (namiot)"],
 "pory": ["Lato","Zima"],
 "tagi_pory": {"Triathlon ultra":["Lato"],"Wspinaczka latem":["Lato"],"Wspinaczka zimą":["Zima"],
               "Ferraty":["Lato"],"Morze":["Lato"],"Skitury":["Zima"]},
 "kategorie": ["Dokumenty i formalności", "..."],
 "pozycje": [{"id":"miniraczki-nakadki-na-buty","kategoria":"Obuwie","nazwa":"Miniraczki (nakładki na buty)","uwaga":"",
              "tagi":[2,3],"zawsze":false,"tylko_zagranica":false,"noclegi":[],"tylko_pora":"Zima"},
             {"id":"lek-przykladowy","kategoria":"Leki","nazwa":"Lek przykładowy","uwaga":"",
              "tagi":[],"zawsze":true,"tylko_zagranica":false,"noclegi":[],"tylko_pora":""}]}
```

`tagi_pory` trzyma tylko sporty ograniczone sezonowo (klucz = nazwa sportu, więc zmiana kolejności nic nie psuje;
zmiana nazwy przepisuje klucz); sport bez wpisu = obie pory. `tylko_pora` pozycji: `""` = każda pora.
Kolejność `pozycje` = kolejność na liście; `kategorie` = kolejność sekcji. `id` służy do localStorage na telefonie —
nie zmieniać ręcznie.

Reguła widoczności — trzy warunki naraz:
- pozycja ma flagę `zawsze` **albo** którykolwiek z zaznaczonych sportów **dostępnych w wybranej porze** **albo**
  którykolwiek z zaznaczonych noclegów (wszystko sumuje się),
- nie jest „tylko zagranica” albo wybrano Zagranica,
- nie ma `tylko_pora` albo `tylko_pora` = wybrana pora roku.

Pliki v1 (11 „sportów”), v2 (aktywności + cele + rodzaj) i v3 (bez pory roku) program czyta i migruje w locie
(`model.migruj_v1/_v2/_v3`); zapis idzie jako v4. Migracja v3 → v4 nadaje sportom domyślne pory po nazwie
(`DOMYSLNE_TAGI_PORY`), pozycjom — brak ograniczenia. Archiwum: `zrodla/sprzet_v1.json`, `zrodla/sprzet_v2.json`.

## Kontrola po zmianach — `python -m pytest tests`

Testy to niezmienniki (reguła widoczności liczona niezależnie od `Baza.widoczne`, sumowanie tagów i noclegów, pora roku,
słowniki, migracje), nie liczby kontrolne — baza może żyć bez poprawiania testów. Wymagają obecności w bazie sportów
„Skitury” (tylko zima) i „Bieganie” (obie pory) oraz pozycji „Miniraczki” z flagą „tylko zima”.

## Pułapki

- **Plik HTML na iPhonie**: z aplikacji Pliki otwiera się w Quick Look — bez localStorage, odhaczenia nie przetrwają.
  Na iPhone'a: PDF; plik HTML działa normalnie na Androidzie i na PC.
- Leki są w bazie — przy wysyłaniu komuś PDF/HTML pamiętać, że kategoria „Leki” jest w pliku.
- Tag „Ferraty” powstał automatycznie jako kopia „Wspinaczka” bez sprzętu czysto linowego (liny, ekspresy, karabinki
  stalowe, Reverso, przyrządy zaciskowe, magnezja, buty wspinaczkowe) — do przejrzenia w matrycy.
- „Morze” to jedyny tag miejsca (krem SPF, kąpielówki, bojka, ręcznik) — reszta bazy jest sterowana sportami; tagować nim
  to, co zależy od miejsca, nie od sportu.
- Gwizdek: tylko „Góry wysokie i lodowce” + „Bieganie ultra” (nie ma go na skiturach ani na ferratach — świadoma decyzja 09/2026).
- Zaznaczony sport, który po zmianie pory roku jest wyszarzony, **zostaje zaznaczony** (nie liczy się do listy); po powrocie
  do jego pory znów działa. Ustawienia zapamiętują porę roku razem z resztą wyboru.

## Do zrobienia

- Przejrzeć tag „Ferraty” w matrycy (folia NRC, elektrolity — obowiązkowe na ultra, zostały jako ogólne).
- Rozważyć powrót butów podejściowych (usunięte na rzecz kroksów).
- Przejrzeć pozycje „tylko lato / tylko zima” poza bieganiem (dziś tylko 4 pozycje zimowe do biegania).
