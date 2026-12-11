"""Okno główne (kompaktowe, dwie zakładki): „Wybór” = kraj + noclegi + pora roku + sporty (tagi) + wyjścia,
„Lista” = podgląd z odhaczaniem.
Edycja bazy (w tym leków) w osobnym, szerokim oknie „Baza sprzętu”; słowniki tagów w dialogu Grupy.
"""
from __future__ import annotations

import datetime
from pathlib import Path

from PyQt6.QtCore import QSettings, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QColor, QDesktopServices, QKeySequence
from PyQt6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QCheckBox, QDialog, QDialogButtonBox, QFileDialog,
    QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMessageBox, QPushButton, QRadioButton, QSizePolicy, QTableView,
    QTabWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from . import export_html, sciezki
from .model import Baza, Wybor
from .table_model import KOL_KATEGORIA, KOL_NAZWA, KOL_STALE, KOL_UWAGA, FiltrProxy, MatrycaModel
from .widgety import AKCENT, ROLA_ID, ROLA_UWAGA, KategoriaDelegate, Odhaczenia, PionowyNaglowek, PozycjaDelegate

try:
    from . import export_pdf
except ImportError:          # brak reportlab — przycisk PDF wyłączony, reszta działa
    export_pdf = None

KOLUMNY_TAGOW = 2            # checkboxy tagów w oknie głównym


def _akcja(parent, tekst, slot, skrot=None, tip=None) -> QAction:
    a = QAction(tekst, parent)
    if skrot: a.setShortcut(QKeySequence(skrot))
    if tip: a.setToolTip(tip); a.setStatusTip(tip)
    if slot: a.triggered.connect(slot)
    return a


# =====================================================================================
#  Grupy — słowniki: tagi / noclegi (dodaj, usuń, zmień nazwę, kolejność)
# =====================================================================================
class GrupyDialog(QDialog):
    OPISY = {
        "tagi": "Sporty (tagi) — DODAJĄ pozycje: pozycja wchodzi na listę, gdy ma dowolny z zaznaczonych sportów. "
                "Wielokrotny wybór w oknie głównym. Pory roku pod listą: sport niedostępny w wybranej porze jest "
                "w oknie głównym wyszarzony i nie dodaje pozycji.",
        "noclegi": "Noclegi — jak tagi: wielokrotny wybór w oknie głównym, DODAJĄ pozycje z zaznaczonym noclegiem. "
                   "Pozycja bez żadnego noclegu nie zależy od noclegu.",
        "kategorie": "Kategorie — sekcje listy, w tej kolejności. Nową kategorię można też wpisać wprost w tabeli bazy. "
                     "Usunąć można tylko pustą kategorię (bez pozycji).",
    }
    TYTULY = {"tagi": "Sporty (tagi)", "noclegi": "Noclegi", "kategorie": "Kategorie"}

    def __init__(self, baza: Baza, parent=None):
        super().__init__(parent)
        self.baza = baza
        self.zmieniono = False
        self.setWindowTitle("Grupy — sporty, noclegi, kategorie")
        v = QVBoxLayout(self)
        self.tabs = QTabWidget(); v.addWidget(self.tabs, 1)
        self.listy: dict[str, QListWidget] = {}
        for grupa in Baza.GRUPY:
            w = QWidget(); vv = QVBoxLayout(w)
            l_op = QLabel(self.OPISY[grupa]); l_op.setWordWrap(True); l_op.setStyleSheet("color:#666"); vv.addWidget(l_op)
            lw = QListWidget(); lw.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.EditKeyPressed)
            lw.itemChanged.connect(lambda it, g=grupa: self._nazwa(g, it))
            vv.addWidget(lw, 1)
            h = QHBoxLayout()
            for tekst, slot in (("Dodaj…", lambda _, g=grupa: self.dodaj(g)), ("Usuń", lambda _, g=grupa: self.usun(g)),
                                ("▲", lambda _, g=grupa: self.przesun(g, -1)), ("▼", lambda _, g=grupa: self.przesun(g, 1))):
                b = QPushButton(tekst); b.clicked.connect(slot); h.addWidget(b)
            h.addStretch(1); vv.addLayout(h)
            if grupa == "tagi":                      # pory roku zaznaczonego sportu
                hp = QHBoxLayout(); hp.addWidget(QLabel("Dostępny w porze roku:"))
                self.chk_pory: list[QCheckBox] = []
                for pora in self.baza.pory:
                    c = QCheckBox(pora); c.toggled.connect(self._pory_tagu); hp.addWidget(c); self.chk_pory.append(c)
                hp.addStretch(1); vv.addLayout(hp)
                lw.currentRowChanged.connect(self._pokaz_pory)
            self.listy[grupa] = lw
            self.tabs.addTab(w, self.TYTULY[grupa])
        l_i = QLabel("Zmiana nazwy: dwuklik (kategoria — zmienia się też we wszystkich jej pozycjach). Usunięcie tagu zdejmuje go "
                     "ze wszystkich pozycji (nieodwracalne po zapisie bazy). Kraj (Polska/Zagranica) i pora roku (Lato/Zima) są stałe — to flagi, nie słowniki.")
        l_i.setWordWrap(True); l_i.setStyleSheet("color:#888;font-size:11px"); v.addWidget(l_i)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close); bb.rejected.connect(self.reject); bb.accepted.connect(self.accept)
        v.addWidget(bb)
        self.resize(520, 420)
        self._odswiez()

    def _odswiez(self):
        for grupa, lw in self.listy.items():
            lw.blockSignals(True); lw.clear()
            for i, n in enumerate(getattr(self.baza, grupa)):
                it = QListWidgetItem(f"{n}"); it.setFlags(it.flags() | Qt.ItemFlag.ItemIsEditable)
                tip = f"{self.baza.uzycia_tagu(grupa, i)} pozycji"
                if grupa == "tagi":
                    pory = self.baza.pory_tagu(i)
                    tip += f"\nPora roku: {' + '.join(pory)}"
                    if len(pory) < len(self.baza.pory): it.setForeground(QColor("#1F6FB2"))   # ograniczony sezonowo
                it.setToolTip(tip)
                lw.addItem(it)
            lw.blockSignals(False)
        if "tagi" in self.listy: self._pokaz_pory(self.listy["tagi"].currentRow())

    def _pokaz_pory(self, idx: int):
        """Checkboxy pór roku pokazują zaznaczony sport (edycja nazwy w liście nie zmienia pór)."""
        ok = 0 <= idx < len(self.baza.tagi)
        pory = self.baza.pory_tagu(idx) if ok else []
        for c in self.chk_pory:
            c.blockSignals(True); c.setEnabled(ok); c.setChecked(c.text() in pory); c.blockSignals(False)

    def _pory_tagu(self, _on: bool):
        idx = self.listy["tagi"].currentRow()
        if idx < 0: return
        try:
            self.baza.ustaw_pory_tagu(idx, [c.text() for c in self.chk_pory if c.isChecked()])
            self.zmieniono = True
        except ValueError as e:
            QMessageBox.warning(self, "Pora roku", str(e))
        self._odswiez(); self.listy["tagi"].setCurrentRow(idx)

    def _nazwa(self, grupa: str, it: QListWidgetItem):
        lw = self.listy[grupa]; idx = lw.row(it)
        try:
            self.baza.nazwij_tag(grupa, idx, it.text())
            self.zmieniono = True
        except ValueError as e:
            QMessageBox.warning(self, "Nazwa", str(e))
        self._odswiez(); lw.setCurrentRow(idx)

    def dodaj(self, grupa: str):
        n, ok = QInputDialog.getText(self, f"{'Nowa kategoria' if grupa == 'kategorie' else 'Nowy tag'} — {self.TYTULY[grupa]}", "Nazwa:")
        if not ok or not n.strip(): return
        try:
            idx = self.baza.dodaj_tag(grupa, n)
        except ValueError as e:
            QMessageBox.warning(self, "Nazwa", str(e)); return
        self.zmieniono = True; self._odswiez(); self.listy[grupa].setCurrentRow(idx)

    def usun(self, grupa: str):
        lw = self.listy[grupa]; idx = lw.currentRow()
        if idx < 0: return
        lista = getattr(self.baza, grupa)
        if grupa == "noclegi" and len(lista) <= 1:
            QMessageBox.warning(self, "Usuń", "Musi zostać co najmniej jeden nocleg."); return
        n = self.baza.uzycia_tagu(grupa, idx)
        if grupa == "kategorie":
            if n:
                QMessageBox.warning(self, "Usuń kategorię", f"Kategoria „{lista[idx]}” ma {n} pozycji — najpierw przenieś je "
                                    "do innej kategorii (dwuklik w kolumnie Kategoria) albo usuń."); return
            pytanie = f"Usunąć pustą kategorię „{lista[idx]}”?"
        else:
            pytanie = f"Usunąć „{lista[idx]}”?\nTag zniknie z {n} pozycji."
        if QMessageBox.question(self, "Usuń", pytanie) != QMessageBox.StandardButton.Yes:
            return
        self.baza.usun_tag(grupa, idx); self.zmieniono = True; self._odswiez()
        if lw.count(): lw.setCurrentRow(min(idx, lw.count() - 1))

    def przesun(self, grupa: str, delta: int):
        lw = self.listy[grupa]; idx = lw.currentRow()
        if idx < 0: return
        nowy = self.baza.przesun_tag(grupa, idx, delta)
        if nowy != idx: self.zmieniono = True
        self._odswiez(); lw.setCurrentRow(nowy)


# =====================================================================================
#  Okno bazy — matryca pozycje × tagi
# =====================================================================================
class BazaOkno(QMainWindow):
    """Osobne, szerokie okno z matrycą. Współdzieli model z oknem głównym; zamknięcie = ukrycie."""

    def __init__(self, glowne: "MainWindow"):
        super().__init__(glowne, Qt.WindowType.Window)
        self.g = glowne
        self.model, self.proxy = glowne.model, glowne.proxy
        self.setWindowTitle("Baza sprzętu")
        self._akcje()
        self._zbuduj_ui()
        self.resize(1500, 850)
        g = glowne.s.value("geometria_baza")
        if g: self.restoreGeometry(g)

    def _akcje(self):
        self.a_dodaj = _akcja(self, "Dodaj pozycję", self.dodaj, "Ctrl+N", "Wstawia pod zaznaczoną (kopiuje kategorię i tagi)")
        self.a_usun = _akcja(self, "Usuń pozycję", self.usun, "Del")
        self.a_gora = _akcja(self, "Przesuń w górę", lambda: self.przesun(-1), "Ctrl+Up")
        self.a_dol = _akcja(self, "Przesuń w dół", lambda: self.przesun(+1), "Ctrl+Down")
        for a in (self.a_usun, self.a_gora, self.a_dol):      # Del/Ctrl+strzałki tylko w tabeli
            a.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.a_zamknij = _akcja(self, "Zamknij okno", self.close, "Ctrl+W")
        mb = self.menuBar()
        m = mb.addMenu("&Plik"); m.addActions([self.g.a_nowa, self.g.a_otworz, self.g.a_zapisz, self.g.a_zapisz_jako]); m.addSeparator(); m.addAction(self.a_zamknij)
        m = mb.addMenu("&Baza"); m.addActions([self.a_dodaj, self.a_usun, self.a_gora, self.a_dol]); m.addSeparator()
        m.addAction(self.g.a_grupy)

    def _zbuduj_ui(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(8, 8, 8, 8); v.setSpacing(6)
        h = QHBoxLayout()
        def przycisk(akcja: QAction, tekst=None):
            b = QPushButton(tekst or akcja.text()); b.clicked.connect(akcja.trigger)
            b.setToolTip(akcja.toolTip()); h.addWidget(b, 0); return b
        przycisk(self.g.a_otworz, "Otwórz…"); przycisk(self.g.a_zapisz, "Zapisz  (Ctrl+S)")
        h.addSpacing(16)
        przycisk(self.a_dodaj, "Dodaj  (Ctrl+N)"); przycisk(self.a_usun, "Usuń  (Del)")
        przycisk(self.a_gora, "▲"); przycisk(self.a_dol, "▼")
        h.addSpacing(16)
        przycisk(self.g.a_grupy, "Grupy…")
        h.addSpacing(16)
        self.chk_tylko = QCheckBox("Tylko pozycje z bieżącej listy")
        self.chk_tylko.setToolTip("Zawęża tabelę do pozycji, które trafią na listę z okna głównego")
        h.addWidget(self.chk_tylko, 0)
        self.e_szukaj = QLineEdit(); self.e_szukaj.setPlaceholderText("Szukaj…"); self.e_szukaj.setClearButtonEnabled(True)
        h.addWidget(self.e_szukaj, 1)
        v.addLayout(h)
        self.chk_tylko.toggled.connect(lambda val: self.proxy.ustaw(tylko_widoczne=val))
        self.e_szukaj.textChanged.connect(lambda t: self.proxy.ustaw(tekst=t))

        self.tabela = QTableView()
        self.tabela.setModel(self.proxy)
        self.tabela.setItemDelegateForColumn(KOL_KATEGORIA, KategoriaDelegate(self.model, self.tabela))
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.EditKeyPressed
                                    | QAbstractItemView.EditTrigger.AnyKeyPressed)
        self.tabela.verticalHeader().setDefaultSectionSize(24)
        self.tabela.setHorizontalHeader(PionowyNaglowek(self.tabela))
        hh = self.tabela.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Interactive); hh.setStretchLastSection(False)
        self.tabela.addActions([self.a_usun, self.a_gora, self.a_dol])
        self.model.przesortowano.connect(self._po_sortowaniu)
        self.szerokosci()
        v.addWidget(self.tabela, 1)

        l_info = QLabel("Pomarańczowe wiersze = trafią na bieżącą listę (wybór w oknie głównym), niebieskie = „zawsze”. "
                        "Dwuklik edytuje tekst. Kolumny pionowe: tagi (DODAJĄ: pozycja wchodzi, gdy ma dowolny zaznaczony), "
                        "Zawsze = na liście niezależnie od tagów (leki), Zagranica = tylko zagranica, "
                        "Tylko lato / Tylko zima = pozycja wchodzi wyłącznie w tej porze roku (bez zaznaczenia: zawsze), "
                        "noclegi DODAJĄ jak tagi (pozycja wchodzi, gdy wybrano jej nocleg). Leki: kategoria „Leki” + Zawsze — każdy wpisuje swoje.")
        l_info.setWordWrap(True); l_info.setStyleSheet("color:#888;padding:0 4px;font-size:11px")
        v.addWidget(l_info)
        self.setCentralWidget(w)
        self.legenda()

    def szerokosci(self):
        t = self.tabela
        t.setColumnWidth(KOL_KATEGORIA, 170); t.setColumnWidth(KOL_NAZWA, 330); t.setColumnWidth(KOL_UWAGA, 260)
        for c in range(KOL_STALE, self.model.columnCount()):
            t.setColumnWidth(c, {"tag": 36, "zawsze": 46, "zagr": 46, "pora": 46}.get(self.model.sekcja(c), 52))

    def legenda(self):
        """Po zmianie słowników: przelicz wysokość pionowego nagłówka."""
        hh = self.tabela.horizontalHeader()
        hh.updateGeometry(); hh.viewport().update()

    def _wiersz_zrodlowy(self) -> int | None:
        idx = self.tabela.currentIndex()
        return self.proxy.mapToSource(idx).row() if idx.isValid() else None

    def pokaz_pozycje(self, pid: str):
        """Otwiera okno i zaznacza pozycję o danym id."""
        self.show(); self.raise_(); self.activateWindow()
        for w, p in enumerate(self.model.baza.pozycje):
            if p.id == pid:
                self.chk_tylko.setChecked(False); self.e_szukaj.clear()
                idx = self.proxy.mapFromSource(self.model.index(w, KOL_NAZWA))
                self.tabela.setCurrentIndex(idx); self.tabela.scrollTo(idx); self.tabela.setFocus()
                return

    def dodaj(self):
        w = self.model.dodaj_po(self._wiersz_zrodlowy())
        idx = self.proxy.mapFromSource(self.model.index(w, KOL_NAZWA))
        if not idx.isValid():   # nowy wiersz odfiltrowany — zdejmij filtry
            self.chk_tylko.setChecked(False); self.e_szukaj.clear()
            idx = self.proxy.mapFromSource(self.model.index(w, KOL_NAZWA))
        self.tabela.setCurrentIndex(idx); self.tabela.scrollTo(idx); self.tabela.setFocus()
        QTimer.singleShot(0, lambda: self.tabela.edit(idx))

    def usun(self):
        wiersze = sorted({self.proxy.mapToSource(i).row() for i in self.tabela.selectionModel().selectedRows()})
        if not wiersze: return
        poz = self.model.baza.pozycje
        nazwy = "\n".join(poz[w].nazwa for w in wiersze[:8]) + ("\n…" if len(wiersze) > 8 else "")
        if QMessageBox.question(self, "Usuń", f"Usunąć {len(wiersze)} pozycji?\n\n{nazwy}") == QMessageBox.StandardButton.Yes:
            self.model.usun(wiersze)

    def _po_sortowaniu(self, pid: str):
        """Model przesortował bazę wg kategorii (po dodaniu / zmianie kategorii) — zaznacz tę samą pozycję."""
        w = self.model.wiersz_id(pid)
        if w is None: return
        idx = self.proxy.mapFromSource(self.model.index(w, KOL_NAZWA))
        if idx.isValid(): self.tabela.setCurrentIndex(idx); self.tabela.scrollTo(idx)

    def przesun(self, delta: int):
        w = self._wiersz_zrodlowy()
        if w is None: return
        nowy = self.model.przesun(w, delta)
        idx = self.proxy.mapFromSource(self.model.index(nowy, self.tabela.currentIndex().column()))
        self.tabela.setCurrentIndex(idx)

    def closeEvent(self, ev):
        self.g.s.setValue("geometria_baza", self.saveGeometry())
        ev.accept()


# =====================================================================================
#  Okno główne — zakładka „Wybór” (tagi, kraj, nocleg, wyjścia) i „Lista” (podgląd + odhaczanie)
# =====================================================================================
class MainWindow(QMainWindow):
    def __init__(self, sciezka_danych: Path | None = None):
        super().__init__()
        self.s = QSettings("Altercraft", "Pakowanie")
        # program i baza są rozdzielone: start pusty, chyba że podano plik albo włączone „wczytuj ostatnią bazę”
        self.sciezka: Path | None = None
        self.baza = Baza()
        p = sciezka_danych or (self.s.value("dane") if self.wczytuj_ostatnia() else None)
        if p and Path(p).exists():
            b = self._wczytaj(Path(p))
            if b is not None: self.sciezka, self.baza = Path(p), b
        self.baza.sortuj_wg_kategorii()           # baza zawsze ułożona blokami wg kategorii
        self.dirty = False
        self.odh = Odhaczenia(self._plik_odh())
        self._t_odh = QTimer(self); self._t_odh.setSingleShot(True); self._t_odh.setInterval(400)
        self._t_odh.timeout.connect(lambda: self.odh.zapisz())
        self._buduje = False
        self.chk_tag: list[QCheckBox] = []
        self.chk_nocleg: list[QCheckBox] = []

        self.model = MatrycaModel(self.baza, self)
        self.model.zmieniono.connect(self._oznacz_dirty)
        self.proxy = FiltrProxy(self)
        self.proxy.setSourceModel(self.model)

        # odświeżanie podglądu listy — sklejone w jeden przebieg na pętlę zdarzeń
        self._t_lista = QTimer(self); self._t_lista.setSingleShot(True); self._t_lista.setInterval(0)
        self._t_lista.timeout.connect(self._odswiez_liste)
        for sig in (self.model.dataChanged, self.model.rowsInserted, self.model.rowsRemoved,
                    self.model.rowsMoved, self.model.modelReset):
            sig.connect(lambda *_: self._t_lista.start())

        self._akcje()
        self._zbuduj_ui()
        self.okno_bazy = BazaOkno(self)           # tworzone od razu, pokazywane na żądanie
        self._zbuduj_tagi()
        self._wypelnij_comba()
        self._przywroc_parametry()
        self._odswiez_filtr()
        self.resize(400, 520)
        self._tytul()

    # ---------- budowa UI ----------
    def _akcje(self):
        self.a_nowa = _akcja(self, "Nowa (pusta) baza", self.nowa, None, "Pusta baza ze słownikami (sporty, noclegi, kategorie) bieżącej; plik wskażesz przy zapisie")
        self.a_otworz = _akcja(self, "Otwórz bazę…", self.otworz, "Ctrl+O")
        self.a_zapisz = _akcja(self, "Zapisz bazę", self.zapisz, "Ctrl+S")
        self.a_zapisz_jako = _akcja(self, "Zapisz bazę jako…", self.zapisz_jako, "Ctrl+Shift+S")
        self.a_ostatnia = _akcja(self, "Przy starcie wczytuj ostatnią bazę", None, None,
                                 "Wyłączone: program startuje pusty, bazę otwierasz ręcznie (Ctrl+O)")
        self.a_ostatnia.setCheckable(True); self.a_ostatnia.setChecked(self.wczytuj_ostatnia())
        self.a_ostatnia.toggled.connect(lambda on: self.s.setValue("wczytuj_ostatnia", "true" if on else "false"))
        self.a_baza = _akcja(self, "Edytuj bazę sprzętu…", self.edytuj_baze, "Ctrl+B", "Matryca pozycje × tagi w osobnym oknie (tam też leki)")
        self.a_grupy = _akcja(self, "Grupy (sporty / noclegi / kategorie)…", self.grupy, "Ctrl+G",
                              "Dodawanie, usuwanie, zmiana nazw, kolejności i pór roku sportów")
        self.a_koniec = _akcja(self, "Zakończ", self.close, "Ctrl+Q")
        self.a_plik = _akcja(self, "Zapisz jako plik HTML…", self.zapisz_plik_html, "Ctrl+E",
                             "Jeden plik HTML do otwarcia na telefonie / dowolnym urządzeniu")
        self.a_pdf = _akcja(self, "Zapisz jako PDF…", self.zapisz_pdf, "Ctrl+P",
                            "PDF w formacie na telefon z klikalnymi checkboxami (iPhone: aplikacja Pliki)")
        self.a_pdf.setEnabled(export_pdf is not None)
        self.a_wyczysc = _akcja(self, "Wyczyść odhaczenia", self.wyczysc_odhaczenia, None, "Zeruje odhaczenia bieżącej listy")
        self.a_ukryj = _akcja(self, "Ukryj odhaczone", self.ukryj_odhaczone, "Ctrl+H"); self.a_ukryj.setCheckable(True)
        self.a_zeruj = _akcja(self, "Odznacz wszystkie sporty", self.zeruj_tagi, "Ctrl+0")

        mb = self.menuBar()
        m = mb.addMenu("&Plik")
        m.addActions([self.a_nowa, self.a_otworz, self.a_zapisz, self.a_zapisz_jako]); m.addSeparator()
        m.addAction(self.a_ostatnia); m.addSeparator(); m.addAction(self.a_koniec)
        m = mb.addMenu("&Lista")
        m.addActions([self.a_pdf, self.a_plik]); m.addSeparator()
        m.addActions([self.a_ukryj, self.a_wyczysc, self.a_zeruj])
        m = mb.addMenu("&Baza")
        m.addActions([self.a_baza, self.a_grupy])

    def _zbuduj_ui(self):
        self.tabs = QTabWidget()
        self.tabs.addTab(self._zakladka_wybor(), "Wybór")
        self.tabs.addTab(self._zakladka_lista(), "Lista")
        self.tabs.currentChanged.connect(lambda i: i == 1 and self._t_lista.start())
        self.setCentralWidget(self.tabs)
        self.statusBar().showMessage(str(self.sciezka))

    def _zakladka_wybor(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(8, 8, 8, 8); v.setSpacing(6)
        # kolejność wyboru: kraj (1) -> noclegi (wiele) -> pora roku (1) -> sporty (wiele, szarzone porą)
        self.gb_kraj = QGroupBox("Kraj")
        h = QHBoxLayout(self.gb_kraj); h.setContentsMargins(8, 4, 8, 6); h.setSpacing(12)
        self.rb_pl, self.rb_zagr = QRadioButton(), QRadioButton()
        self.bg_kraj = QButtonGroup(self); self.bg_kraj.addButton(self.rb_pl, 0); self.bg_kraj.addButton(self.rb_zagr, 1)
        self.rb_pl.setChecked(True)
        h.addWidget(self.rb_pl); h.addWidget(self.rb_zagr); h.addStretch(1)
        v.addWidget(self.gb_kraj)
        self.bg_kraj.idToggled.connect(lambda _id, on: on and self._odswiez_filtr())
        # noclegi (wielokrotny wybór, suma — jak tagi)
        self.gb_nocleg = QGroupBox("Noclegi  (suma — zaznacz wszystkie, które będą na wyjeździe)")
        self.h_nocleg = QHBoxLayout(self.gb_nocleg); self.h_nocleg.setContentsMargins(8, 4, 8, 6); self.h_nocleg.setSpacing(12)
        self.h_nocleg.addStretch(1)
        v.addWidget(self.gb_nocleg)
        # pora roku (jeden wybór) — szarzy sporty i ogranicza pozycje „tylko lato / tylko zima”
        self.gb_pora = QGroupBox("Pora roku")
        h = QHBoxLayout(self.gb_pora); h.setContentsMargins(8, 4, 8, 6); h.setSpacing(12)
        self.rb_pora: list[QRadioButton] = []
        self.bg_pora = QButtonGroup(self)
        h.addStretch(1)
        v.addWidget(self.gb_pora)
        self.bg_pora.idToggled.connect(lambda _id, on: on and self._zastosuj_pore())
        # sporty = tagi (wielokrotny wybór) — siatka checkboxów budowana z bazy
        self.gb_tagi = QGroupBox("Sport  (suma — zaznacz dowolnie wiele)")
        self.grid_tagi = QGridLayout(self.gb_tagi); self.grid_tagi.setContentsMargins(8, 4, 8, 6)
        self.grid_tagi.setHorizontalSpacing(12); self.grid_tagi.setVerticalSpacing(2)
        v.addWidget(self.gb_tagi)
        # podsumowanie
        self.l_podsumowanie = QLabel(); self.l_podsumowanie.setWordWrap(True)
        self.l_podsumowanie.setStyleSheet(f"font-weight:600;color:{AKCENT};padding:4px 2px")
        v.addWidget(self.l_podsumowanie)
        v.addStretch(1)
        # wyjścia
        g = QGridLayout(); g.setSpacing(6)
        def przycisk(akcja: QAction, tekst, r, c, styl=""):
            b = QPushButton(tekst); b.clicked.connect(akcja.trigger); b.setToolTip(akcja.toolTip())
            b.setEnabled(akcja.isEnabled())
            if styl: b.setStyleSheet(styl)
            g.addWidget(b, r, c); return b
        b_pdf = przycisk(self.a_pdf, "Zapisz PDF…  (Ctrl+P)", 0, 0, f"font-weight:600;color:{AKCENT}"); b_pdf.setDefault(True)
        przycisk(self.a_plik, "Zapisz HTML…  (Ctrl+E)", 0, 1)
        przycisk(self.a_baza, "Baza sprzętu…  (Ctrl+B)", 1, 0); przycisk(self.a_grupy, "Grupy…  (Ctrl+G)", 1, 1)
        v.addLayout(g)
        return w

    def _zakladka_lista(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(8, 8, 8, 8); v.setSpacing(6)
        self.drzewo = QTreeWidget()
        self.drzewo.setColumnCount(1); self.drzewo.setHeaderHidden(True)
        self.drzewo.setAlternatingRowColors(True)
        self.drzewo.setUniformRowHeights(False)
        self.drzewo.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.drzewo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.drzewo.setIndentation(16)
        self.drzewo.setItemDelegate(PozycjaDelegate(self.drzewo))
        self.drzewo.setToolTip("Klik w kratkę = odhaczone (zapamiętane dla tego zestawu tagów). Dwuklik na tekście otwiera pozycję w bazie.")
        self.drzewo.itemDoubleClicked.connect(self._skocz_do_bazy)
        self.drzewo.itemChanged.connect(self._odhaczono)
        v.addWidget(self.drzewo, 1)
        h = QHBoxLayout()
        self.l_licznik = QLabel(); self.l_licznik.setStyleSheet(f"font-weight:600;color:{AKCENT}")
        self.l_licznik.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)   # nie rozpycha okna
        h.addWidget(self.l_licznik, 1)
        self.chk_ukryj = QCheckBox("Ukryj odhaczone"); self.chk_ukryj.setChecked(self.s.value("ukryj", "false") == "true")
        self.chk_ukryj.toggled.connect(self._ukryj_zmiana)
        h.addWidget(self.chk_ukryj, 0)
        b_w = QPushButton("Wyczyść"); b_w.clicked.connect(self.a_wyczysc.trigger); b_w.setToolTip(self.a_wyczysc.toolTip())
        h.addWidget(b_w, 0)
        v.addLayout(h)
        return w

    def _zbuduj_tagi(self):
        """Checkboxy tagów z bieżącej bazy. Zachowuje zaznaczenia po nazwie."""
        zazn = {c.text() for c in self.chk_tag if c.isChecked()}
        for c in self.chk_tag: self.grid_tagi.removeWidget(c); c.deleteLater()
        self.chk_tag.clear()
        for i, n in enumerate(self.baza.tagi):
            c = QCheckBox(n); c.setChecked(n in zazn); c.toggled.connect(self._odswiez_filtr)
            self.grid_tagi.addWidget(c, i // KOLUMNY_TAGOW, i % KOLUMNY_TAGOW)
            self.chk_tag.append(c)
        self._zastosuj_pore(odswiez=False)

    def pora(self) -> str:
        return next((r.text() for r in self.rb_pora if r.isChecked()), self.baza.pory[0] if self.baza.pory else "")

    def _zastosuj_pore(self, odswiez: bool = True):
        """Sporty niedostępne w wybranej porze roku: wyszarzone (zaznaczenie zostaje, ale nie liczy się)."""
        pora = self.pora()
        for i, c in enumerate(self.chk_tag):
            ok = i < len(self.baza.tagi) and self.baza.tag_dostepny(i, pora)
            c.setEnabled(ok)
            c.setToolTip("" if ok else f"Niedostępne w porze: {pora} (Grupy → Sporty)")
        if odswiez: self._odswiez_filtr()

    def _wypelnij_comba(self):
        """Etykiety radio, checkboxy noclegów i nagłówek bazy z bieżącej bazy (po otwarciu innego pliku też).
        Zaznaczenia noclegów zachowuje po nazwie."""
        self.rb_pl.setText(self.baza.kraje[0]); self.rb_zagr.setText(self.baza.kraje[1] if len(self.baza.kraje) > 1 else "Zagranica")
        pora = self.pora()
        for r in self.rb_pora: self.bg_pora.removeButton(r); self.gb_pora.layout().removeWidget(r); r.deleteLater()
        self.rb_pora.clear()
        for i, n in enumerate(self.baza.pory):
            r = QRadioButton(n); self.bg_pora.addButton(r, i); self.gb_pora.layout().insertWidget(i, r); self.rb_pora.append(r)
        if self.rb_pora:
            self.bg_pora.blockSignals(True)
            next((r for r in self.rb_pora if r.text() == pora), self.rb_pora[0]).setChecked(True)
            self.bg_pora.blockSignals(False)
        self._zastosuj_pore(odswiez=False)
        zazn = {c.text() for c in self.chk_nocleg if c.isChecked()}
        for c in self.chk_nocleg: self.h_nocleg.removeWidget(c); c.deleteLater()
        self.chk_nocleg.clear()
        for i, n in enumerate(self.baza.noclegi):
            c = QCheckBox(n); c.setChecked(n in zazn); c.toggled.connect(self._odswiez_filtr)
            self.h_nocleg.insertWidget(i, c)
            self.chk_nocleg.append(c)
        self.okno_bazy.legenda()

    def _przywroc_parametry(self):
        tagi = set(self.s.value("tagi", []) or [])
        for c in self.chk_tag: c.blockSignals(True); c.setChecked(c.text() in tagi); c.blockSignals(False)
        (self.rb_zagr if self.s.value("zagranica", "false") == "true" else self.rb_pl).setChecked(True)
        noclegi = set(self.s.value("noclegi", []) or [])
        for c in self.chk_nocleg: c.blockSignals(True); c.setChecked(c.text() in noclegi); c.blockSignals(False)
        pora = self.s.value("pora", "")
        for r in self.rb_pora:
            if r.text() == pora: r.setChecked(True)
        self._zastosuj_pore(odswiez=False)

    def _zapamietaj_parametry(self):
        self.s.setValue("tagi", [c.text() for c in self.chk_tag if c.isChecked()])
        self.s.setValue("zagranica", "true" if self.rb_zagr.isChecked() else "false")
        self.s.setValue("noclegi", [c.text() for c in self.chk_nocleg if c.isChecked()])
        self.s.setValue("pora", self.pora())

    # ---------- stan ----------
    def _wczytaj(self, p: Path) -> Baza | None:
        """None = nie udało się (komunikat już pokazany) — wołający zostaje przy tym, co ma."""
        try:
            return Baza.wczytaj(p)
        except FileNotFoundError:
            QMessageBox.warning(None, "Brak danych", f"Nie znaleziono {p}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(None, "Błąd odczytu", f"{p}\n\n{e}")
        return None

    def wybor(self) -> Wybor:
        return Wybor.z(tagi=[i for i, c in enumerate(self.chk_tag) if c.isChecked() and c.isEnabled()],
                       zagranica=self.rb_zagr.isChecked(),
                       noclegi=[i for i, c in enumerate(self.chk_nocleg) if c.isChecked()],
                       pora=self.pora())

    def _nazwa_listy(self) -> str:
        return self.baza.tytul(self.wybor(), datetime.date.today())

    def _odswiez_filtr(self, *_):
        self.model.ustaw_filtr(self.wybor())
        self.proxy.invalidateFilter()
        self._odswiez_liste()

    def _odswiez_liste(self):
        """Przebudowuje drzewo podglądu: kategoria -> pozycje, tak jak na telefonie."""
        if not self.baza.noclegi:
            self.drzewo.clear(); self.l_licznik.setText("Pusta baza"); return
        w = self.wybor()
        poz = self.baza.widoczne(w)
        grupy = self.baza.wg_kategorii(poz)
        odh = self.odh.zbior(self._klucz_odh())
        self._buduje = True
        self.drzewo.setUpdatesEnabled(False)
        self.drzewo.clear()
        for kat, items in grupy:
            top = QTreeWidgetItem([kat])
            f = top.font(0); f.setBold(True); top.setFont(0, f)
            top.setData(0, ROLA_UWAGA, None)
            top.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsAutoTristate)
            for p in items:
                it = QTreeWidgetItem([p.nazwa])
                it.setData(0, ROLA_ID, p.id); it.setData(0, ROLA_UWAGA, p.uwaga)
                it.setToolTip(0, f"{p.nazwa}\n{p.uwaga}" if p.uwaga else p.nazwa)
                it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
                it.setCheckState(0, Qt.CheckState.Checked if p.id in odh else Qt.CheckState.Unchecked)
                top.addChild(it)
            self.drzewo.addTopLevelItem(top)
            self._etykieta_kategorii(top)
        self.drzewo.expandAll()
        self._zastosuj_ukrywanie()
        self.drzewo.setUpdatesEnabled(True)
        self._buduje = False
        self._n_poz, self._n_kat = len(poz), len(grupy)
        self._licznik()
        n_zawsze = sum(1 for p in poz if p.zawsze)
        if w.pusty():
            self.l_podsumowanie.setText(f"Zaznacz co najmniej jeden sport — bez tego na liście są tylko pozycje „zawsze” ({n_zawsze}).")
        else:
            self.l_podsumowanie.setText(f"{len(poz)} pozycji w {len(grupy)} kategoriach\n{self._nazwa_listy()}")
        self.tabs.setTabText(1, f"Lista ({len(poz)})")

    def _klucz_odh(self) -> str:
        return self.wybor().klucz()

    @staticmethod
    def _etykieta_kategorii(top: QTreeWidgetItem):
        kat = top.data(0, Qt.ItemDataRole.UserRole + 2) or top.text(0).split("  (")[0]
        top.setData(0, Qt.ItemDataRole.UserRole + 2, kat)
        n = top.childCount(); k = sum(1 for i in range(n) if top.child(i).checkState(0) == Qt.CheckState.Checked)
        top.setText(0, f"{kat}  ({k}/{n})" if k else f"{kat}  ({n})")

    def _odhaczono(self, item: QTreeWidgetItem, _col: int):
        """Zmiana stanu kratki (ręczna albo przez kategorię auto-tristate)."""
        if self._buduje: return
        pid = item.data(0, ROLA_ID)
        if pid is None: return
        self.odh.ustaw(self._klucz_odh(), pid, item.checkState(0) == Qt.CheckState.Checked)
        self._t_odh.start()
        top = item.parent()
        if top is not None:
            self._etykieta_kategorii(top)
            if self.chk_ukryj.isChecked():
                item.setHidden(item.checkState(0) == Qt.CheckState.Checked)
                top.setHidden(all(top.child(i).isHidden() for i in range(top.childCount())))
        self._licznik()

    def _zastosuj_ukrywanie(self):
        ukryj = self.chk_ukryj.isChecked()
        for i in range(self.drzewo.topLevelItemCount()):
            top = self.drzewo.topLevelItem(i)
            for j in range(top.childCount()):
                ch = top.child(j); ch.setHidden(ukryj and ch.checkState(0) == Qt.CheckState.Checked)
            top.setHidden(ukryj and all(top.child(j).isHidden() for j in range(top.childCount())))

    def _ukryj_zmiana(self, v: bool):
        self.s.setValue("ukryj", "true" if v else "false")
        self.a_ukryj.setChecked(v)
        self._zastosuj_ukrywanie()

    def ukryj_odhaczone(self):
        self.chk_ukryj.setChecked(self.a_ukryj.isChecked())

    def zeruj_tagi(self):
        for c in self.chk_tag: c.blockSignals(True); c.setChecked(False); c.blockSignals(False)
        self._odswiez_filtr()

    def wyczysc_odhaczenia(self):
        n = len(self.odh.zbior(self._klucz_odh()))
        if not n: return
        if QMessageBox.question(self, "Wyczyść odhaczenia", f"Wyzerować {n} odhaczeń listy „{self._nazwa_listy()}”?") != QMessageBox.StandardButton.Yes:
            return
        self.odh.wyczysc(self._klucz_odh()); self.odh.zapisz()
        self._odswiez_liste()

    def _licznik(self):
        n = getattr(self, "_n_poz", 0); k = len(self.odh.zbior(self._klucz_odh()))
        stan = f"<span style='color:#3FA45B'>{k}/{n} odhaczone</span>" if k else f"{n} pozycji"
        self.l_licznik.setText(f"{stan}  ·  {self.baza.nazwy_tagow(self.wybor()) or 'bez sportów'}")
        self.l_licznik.setToolTip(f"{n} pozycji w {getattr(self, '_n_kat', 0)} kategoriach, odhaczonych {k}\n{self.baza.opis_wyboru(self.wybor())}")

    def _skocz_do_bazy(self, item: QTreeWidgetItem, _col: int):
        pid = item.data(0, ROLA_ID)
        if pid is not None:
            self.okno_bazy.pokaz_pozycje(pid)

    def edytuj_baze(self):
        self.okno_bazy.show(); self.okno_bazy.raise_(); self.okno_bazy.activateWindow()

    def grupy(self):
        d = GrupyDialog(self.baza, self)
        d.exec()
        if d.zmieniono:
            self._oznacz_dirty()
            self.baza.sortuj_wg_kategorii()      # zmiana kolejności kategorii = nowa kolejność bloków
            self.model.przeladuj(); self.okno_bazy.szerokosci()
            self._zbuduj_tagi(); self._wypelnij_comba(); self._odswiez_filtr()

    def _oznacz_dirty(self):
        self.dirty = True; self._tytul()

    def _tytul(self):
        t = f"{self.sciezka.name if self.sciezka else '(bez pliku)'}{' *' if self.dirty else ''}"
        self.setWindowTitle(f"Pakowanie — {t}")
        self.okno_bazy.setWindowTitle(f"Baza sprzętu — {t}")

    # ---------- akcje: plik ----------
    def wczytuj_ostatnia(self) -> bool:
        return self.s.value("wczytuj_ostatnia", "true") == "true"

    def _plik_odh(self) -> Path | None:
        return self.sciezka.parent / "odhaczenia.json" if self.sciezka else None

    def _katalog_startowy(self) -> Path:
        return self.sciezka.parent if self.sciezka else sciezki.katalog_programu()

    def _ustaw_baze(self, baza: Baza, sciezka: Path | None, odh_d: dict | None = None):
        """Podmienia bazę w oknie głównym i w oknie bazy; odhaczenia idą z plikiem bazy."""
        self.baza, self.sciezka = baza, sciezka
        self.baza.sortuj_wg_kategorii()
        self.odh = Odhaczenia(self._plik_odh(), odh_d)
        self.model.przeladuj(self.baza); self.okno_bazy.szerokosci()
        self._zbuduj_tagi(); self._wypelnij_comba()
        self.dirty = False; self._tytul(); self._odswiez_filtr()

    def nowa(self):
        """Pusta baza; słowniki (tagi, noclegi, kategorie) przejmuje z bieżącej, żeby nie zaczynać od zera."""
        if not self._potwierdz_porzucenie(): return
        b = Baza(tagi=list(self.baza.tagi), kraje=list(self.baza.kraje), noclegi=list(self.baza.noclegi),
                 pory=list(self.baza.pory), tagi_pory={k: list(v) for k, v in self.baza.tagi_pory.items()},
                 kategorie=list(self.baza.kategorie))
        self._ustaw_baze(b, None)
        self.statusBar().showMessage("Nowa pusta baza — plik wskażesz przy zapisie (Ctrl+S)", 6000)

    def otworz(self):
        if not self._potwierdz_porzucenie(): return
        p, _ = QFileDialog.getOpenFileName(self, "Otwórz bazę", str(self._katalog_startowy()), "JSON (*.json)")
        if not p: return
        b = self._wczytaj(Path(p))
        if b is None: return
        self._ustaw_baze(b, Path(p))
        self.s.setValue("dane", p)
        self.statusBar().showMessage(p)

    def zapisz(self):
        if self.sciezka is None:
            self.zapisz_jako(); return
        try:
            self.baza.zapisz(self.sciezka)
        except OSError as e:
            QMessageBox.critical(self, "Zapis", str(e)); return
        self.dirty = False; self._tytul()
        self.statusBar().showMessage(f"Zapisano {self.sciezka} ({len(self.baza.pozycje)} pozycji)", 4000)

    def zapisz_jako(self):
        start = self.sciezka or (sciezki.katalog_programu() / "sprzet.json")
        p, _ = QFileDialog.getSaveFileName(self, "Zapisz bazę jako", str(start), "JSON (*.json)")
        if not p: return
        if not p.lower().endswith(".json"): p += ".json"
        nowa = Path(p)
        try:
            self.baza.zapisz(nowa)
        except OSError as e:
            QMessageBox.critical(self, "Zapis", str(e)); return
        if nowa != self.sciezka:                 # odhaczenia jadą razem z bazą do nowego katalogu
            self.sciezka = nowa
            self.odh = Odhaczenia(self._plik_odh(), self.odh.d); self.odh.zapisz()
        self.s.setValue("dane", str(nowa))
        self.dirty = False; self._tytul()
        self.statusBar().showMessage(f"Zapisano {nowa} ({len(self.baza.pozycje)} pozycji)", 4000)

    def _potwierdz_porzucenie(self) -> bool:
        if not self.dirty: return True
        r = QMessageBox.question(self, "Niezapisane zmiany", "Zapisać zmiany w bazie przed kontynuacją?",
                                 QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
        if r == QMessageBox.StandardButton.Save: self.zapisz(); return not self.dirty
        return r == QMessageBox.StandardButton.Discard

    def closeEvent(self, ev):
        if not self._potwierdz_porzucenie():
            ev.ignore(); return
        self.s.setValue("geometria", self.saveGeometry())
        self._zapamietaj_parametry()
        self.okno_bazy.close()
        if self._t_odh.isActive(): self._t_odh.stop(); self.odh.zapisz()
        ev.accept()

    # ---------- akcje: wyjścia ----------
    def _generuj_do(self, p: Path) -> int:
        p.parent.mkdir(parents=True, exist_ok=True)
        n = export_html.zapisz(self.baza, p, self.wybor())
        self.statusBar().showMessage(f"Lista: {n} pozycji → {p}", 6000)
        return n

    def _sprawdz_przed_eksportem(self) -> bool:
        """Pusty wybór -> ostrzeżenie; baza z niezapisanymi zmianami: zapisać / generować mimo to / anuluj."""
        if self.wybor().pusty():
            QMessageBox.warning(self, "Pusta lista", "Nie zaznaczono żadnego sportu — na liście byłyby tylko pozycje „zawsze”."); return False
        if not self.dirty: return True
        r = QMessageBox.question(self, "Niezapisane zmiany",
                                 "Baza ma niezapisane zmiany. Lista i tak powstanie z bieżącego stanu — zapisać bazę?",
                                 QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Ignore | QMessageBox.StandardButton.Cancel)
        if r == QMessageBox.StandardButton.Save: self.zapisz()
        return r != QMessageBox.StandardButton.Cancel

    def _domyslna_nazwa(self, rozsz: str) -> Path:
        return sciezki.katalog_list(self.sciezka) / f"lista_{datetime.date.today().isoformat()}_{export_html.slug_nazwy(self.baza.nazwy_tagow(self.wybor()))}.{rozsz}"

    def _po_zapisie(self, tytul: str, n: int, p: str, info: str, otworz: str):
        m = QMessageBox(self); m.setWindowTitle(tytul); m.setText(f"{n} pozycji\n{p}"); m.setInformativeText(info)
        b_open = m.addButton(otworz, QMessageBox.ButtonRole.AcceptRole)
        m.addButton("Zamknij", QMessageBox.ButtonRole.RejectRole)
        m.exec()
        if m.clickedButton() is b_open:
            QDesktopServices.openUrl(QUrl.fromLocalFile(p))

    def zapisz_plik_html(self):
        """Jeden plik HTML — do otwarcia na telefonie (Android) lub dowolnym urządzeniu."""
        if not self._sprawdz_przed_eksportem(): return
        p, _ = QFileDialog.getSaveFileName(self, "Zapisz listę jako plik HTML", str(self._domyslna_nazwa("html")), "HTML (*.html)")
        if not p: return
        n = self._generuj_do(Path(p))
        self._po_zapisie("Plik HTML zapisany", n, p,
                         "Odhaczenia trzymają się w pamięci przeglądarki, w której plik zostanie otwarty. "
                         "Na iPhonie plik z aplikacji Pliki otwiera się w podglądzie bez zapamiętywania — tam lepiej PDF.",
                         "Otwórz w przeglądarce")

    def zapisz_pdf(self):
        """PDF na telefon z checkboxami-polami formularza (działa w Plikach na iOS)."""
        if export_pdf is None:
            QMessageBox.warning(self, "PDF", "Brak biblioteki reportlab: pip install reportlab"); return
        if not self._sprawdz_przed_eksportem(): return
        p, _ = QFileDialog.getSaveFileName(self, "Zapisz listę jako PDF", str(self._domyslna_nazwa("pdf")), "PDF (*.pdf)")
        if not p: return
        Path(p).parent.mkdir(parents=True, exist_ok=True)
        try:
            n = export_pdf.generuj(self.baza, p, self.wybor())
        except PermissionError:
            QMessageBox.critical(self, "PDF", "Plik jest otwarty w innym programie — zamknij go i spróbuj ponownie."); return
        self.statusBar().showMessage(f"PDF: {n} pozycji → {p}", 6000)
        self._po_zapisie("PDF zapisany", n, p,
                         "Na iPhonie: zapisać do aplikacji Pliki i otwierać stamtąd — checkboxy są klikalne, "
                         "odhaczenia zapisują się w pliku. Podgląd załącznika w Mailu jest tylko do odczytu.", "Otwórz")
