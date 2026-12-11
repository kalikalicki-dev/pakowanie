"""QAbstractTableModel nad Baza.pozycje — matryca: tekst + kolumny checkbox.

Kolumny: Kategoria | Pozycja | Uwagi | tagi | Zawsze | Zagranica | Tylko lato / Tylko zima | noclegi
(nagłówki checkboxów pionowe — PionowyNaglowek)
"""
from __future__ import annotations

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor

from .model import Baza, Pozycja, Wybor

KOL_KATEGORIA, KOL_NAZWA, KOL_UWAGA = 0, 1, 2
KOL_STALE = 3


class MatrycaModel(QAbstractTableModel):
    zmieniono = pyqtSignal()   # dowolna modyfikacja danych (dirty)
    przesortowano = pyqtSignal(str)   # po automatycznym sortowaniu wg kategorii: id pozycji do ponownego zaznaczenia

    def __init__(self, baza: Baza, parent=None):
        super().__init__(parent)
        self.baza = baza
        self.filtr = Wybor()               # bieżący podgląd wyjazdu — do kolorowania wierszy
        self.kolor_widoczne = QBrush(QColor("#FFF1E0"))
        self.kolor_zawsze = QBrush(QColor("#E8F1FB"))

    # ---------- układ kolumn ----------
    @property
    def n_tag(self): return len(self.baza.tagi)
    @property
    def kol_zawsze(self): return KOL_STALE + self.n_tag
    @property
    def kol_zagr(self): return self.kol_zawsze + 1
    @property
    def kol_pora0(self): return self.kol_zagr + 1
    @property
    def kol_nocleg0(self): return self.kol_pora0 + len(self.baza.pory)

    def rowCount(self, parent=QModelIndex()): return 0 if parent.isValid() else len(self.baza.pozycje)
    def columnCount(self, parent=QModelIndex()): return self.kol_nocleg0 + len(self.baza.noclegi)

    def czy_checkbox(self, col: int) -> bool: return col >= KOL_STALE

    def sekcja(self, col: int) -> str:
        """tag / zawsze / zagr / pora / nocleg / tekst — do szerokości kolumn i legendy."""
        if col < KOL_STALE: return "tekst"
        if col < self.kol_zawsze: return "tag"
        if col == self.kol_zawsze: return "zawsze"
        if col == self.kol_zagr: return "zagr"
        if col < self.kol_nocleg0: return "pora"
        return "nocleg"

    @staticmethod
    def _skrot(s: str, n: int = 5) -> str:
        return s if len(s) <= n else s[:n - 1] + "."

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Vertical:
            return section + 1 if role == Qt.ItemDataRole.DisplayRole else None
        pelna = self._naglowek(section)
        if role == Qt.ItemDataRole.DisplayRole:
            sek = self.sekcja(section)
            if sek == "tekst": return pelna
            if sek == "tag": return self.baza.tagi[section - KOL_STALE]          # pełna nazwa (nagłówek pionowy)
            if sek == "zawsze": return "Zawsze"
            if sek == "zagr": return "Zagranica"
            if sek == "pora": return f"Tylko {self.baza.pory[section - self.kol_pora0].lower()}"
            return self.baza.noclegi[section - self.kol_nocleg0]
        if role == Qt.ItemDataRole.ToolTipRole:
            return pelna
        return None

    def _naglowek(self, col: int) -> str:
        sek = self.sekcja(col)
        if col == KOL_KATEGORIA: return "Kategoria"
        if col == KOL_NAZWA: return "Pozycja"
        if col == KOL_UWAGA: return "Uwagi"
        if sek == "tag": return f"Tag {col - KOL_STALE + 1}. {self.baza.tagi[col - KOL_STALE]}"
        if sek == "zawsze": return "Zawsze na liście (niezależnie od tagów — np. leki)"
        if sek == "zagr": return "Tylko zagranica"
        if sek == "pora": return f"Tylko {self.baza.pory[col - self.kol_pora0].lower()} — pozycja wchodzi wyłącznie w tej porze roku (bez zaznaczenia: w każdej)"
        return f"Nocleg: {self.baza.noclegi[col - self.kol_nocleg0]} — DODAJE jak tag (pozycja wchodzi, gdy wybrano ten nocleg)"

    # ---------- dane ----------
    def _stan(self, p: Pozycja, col: int) -> bool:
        sek = self.sekcja(col)
        if sek == "tag": return (col - KOL_STALE) in p.tagi
        if sek == "zawsze": return p.zawsze
        if sek == "zagr": return p.tylko_zagranica
        if sek == "pora": return p.tylko_pora == self.baza.pory[col - self.kol_pora0]
        return (col - self.kol_nocleg0) in p.noclegi

    def _ustaw_stan(self, p: Pozycja, col: int, wart: bool) -> None:
        sek = self.sekcja(col)
        if sek == "zagr": p.tylko_zagranica = wart; return
        if sek == "pora":                                      # jedna pora naraz; odznaczenie = każda pora
            p.tylko_pora = self.baza.pory[col - self.kol_pora0] if wart else ""; return
        if sek == "zawsze":
            p.zawsze = wart
            if wart: p.tagi.clear()          # „zawsze” wyklucza tagi — odznacz je
            return
        lista, i = {"tag": (p.tagi, col - KOL_STALE), "nocleg": (p.noclegi, col - self.kol_nocleg0)}[sek]
        if wart and i not in lista: lista.append(i); lista.sort()
        elif not wart and i in lista: lista.remove(i)
        if sek == "tag" and wart: p.zawsze = False   # i odwrotnie: zaznaczenie tagu zdejmuje „zawsze”

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid(): return None
        p = self.baza.pozycje[index.row()]
        col = index.column()
        if self.czy_checkbox(col):
            if role == Qt.ItemDataRole.CheckStateRole:
                return Qt.CheckState.Checked if self._stan(p, col) else Qt.CheckState.Unchecked
            if role == Qt.ItemDataRole.ToolTipRole:
                return self._naglowek(col)
        else:
            if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
                return (p.kategoria, p.nazwa, p.uwaga)[col]
        if role == Qt.ItemDataRole.BackgroundRole:
            if p.widoczna(self.filtr): return self.kolor_widoczne
            if p.zawsze: return self.kolor_zawsze
        if role == Qt.ItemDataRole.TextAlignmentRole and self.czy_checkbox(col):
            return Qt.AlignmentFlag.AlignCenter
        return None

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if not index.isValid(): return False
        p = self.baza.pozycje[index.row()]
        col = index.column()
        if self.czy_checkbox(col) and role == Qt.ItemDataRole.CheckStateRole:
            self._ustaw_stan(p, col, Qt.CheckState(value) == Qt.CheckState.Checked)
        elif not self.czy_checkbox(col) and role == Qt.ItemDataRole.EditRole:
            v = str(value).strip()
            if col == KOL_KATEGORIA:
                if not v: return False
                p.kategoria = v
                self.baza.uporzadkuj_kategorie()
                if self._auto_sortuj(p):             # pozycja przeskoczyła do bloku swojej kategorii — reset zrobił swoje
                    self.zmieniono.emit(); return True
            elif col == KOL_NAZWA:
                if not v: return False
                p.nazwa = v
            else:
                p.uwaga = v
        else:
            return False
        # widoczność mogła się zmienić -> odśwież cały wiersz (kolor)
        self.dataChanged.emit(self.index(index.row(), 0), self.index(index.row(), self.columnCount() - 1))
        self.zmieniono.emit()
        return True

    def flags(self, index):
        f = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if self.czy_checkbox(index.column()):
            return f | Qt.ItemFlag.ItemIsUserCheckable
        return f | Qt.ItemFlag.ItemIsEditable

    # ---------- operacje ----------
    def _auto_sortuj(self, p: Pozycja) -> bool:
        """Baza ma być zawsze ułożona blokami wg kategorii. Po dodaniu / zmianie kategorii pozycji: jeśli kolejność
        się rozjechała — przesortuj (reset modelu) i zgłoś id pozycji, żeby widok ją znów zaznaczył."""
        if self.baza.posortowana_wg_kategorii(): return False
        self.beginResetModel(); self.baza.sortuj_wg_kategorii(); self.endResetModel()
        self.przesortowano.emit(p.id)
        return True

    def wiersz_id(self, pid: str) -> int | None:
        return next((i for i, p in enumerate(self.baza.pozycje) if p.id == pid), None)

    def ustaw_filtr(self, w: Wybor) -> None:
        self.filtr = w
        if self.rowCount():
            self.dataChanged.emit(self.index(0, 0), self.index(self.rowCount() - 1, self.columnCount() - 1),
                                  [Qt.ItemDataRole.BackgroundRole])

    def dodaj_po(self, wiersz: int | None) -> int:
        """Wstawia nową pozycję po podanym wierszu (kopiuje kategorię i tagi); zwraca jej indeks."""
        if wiersz is None or wiersz < 0 or wiersz >= len(self.baza.pozycje):
            poz_wz = self.baza.pozycje[-1] if self.baza.pozycje else None
            nowy = len(self.baza.pozycje)
        else:
            poz_wz = self.baza.pozycje[wiersz]
            nowy = wiersz + 1
        self.beginInsertRows(QModelIndex(), nowy, nowy)
        if poz_wz:
            self.baza.dodaj(poz_wz.kategoria, "Nowa pozycja", indeks=nowy,
                            tagi=list(poz_wz.tagi), zawsze=poz_wz.zawsze,
                            tylko_zagranica=poz_wz.tylko_zagranica, noclegi=list(poz_wz.noclegi),
                            tylko_pora=poz_wz.tylko_pora)
        else:
            self.baza.dodaj("Różne", "Nowa pozycja", indeks=nowy)
        self.endInsertRows()
        p = self.baza.pozycje[nowy]
        if self._auto_sortuj(p): nowy = self.wiersz_id(p.id)
        self.zmieniono.emit()
        return nowy

    def usun(self, wiersze: list[int]) -> None:
        for w in sorted(set(wiersze), reverse=True):
            self.beginRemoveRows(QModelIndex(), w, w)
            del self.baza.pozycje[w]
            self.endRemoveRows()
        self.zmieniono.emit()

    def przesun(self, wiersz: int, delta: int) -> int:
        cel = wiersz + delta
        if not (0 <= wiersz < self.rowCount()) or not (0 <= cel < self.rowCount()):
            return wiersz
        if self.baza.pozycje[wiersz].kategoria != self.baza.pozycje[cel].kategoria:
            return wiersz                       # ▲▼ tylko wewnątrz kategorii (kolejność bloków = Grupy → Kategorie)
        dest = cel + 1 if delta > 0 else cel      # destinationChild = indeks PRZED którym wstawiamy
        if not self.beginMoveRows(QModelIndex(), wiersz, wiersz, QModelIndex(), dest):
            return wiersz
        self.baza.pozycje.insert(cel, self.baza.pozycje.pop(wiersz))
        self.endMoveRows()
        self.zmieniono.emit()
        return cel

    def przeladuj(self, baza: Baza | None = None) -> None:
        """Pełny reset — po otwarciu innego pliku albo po zmianie słowników (liczba kolumn)."""
        self.beginResetModel()
        if baza is not None:
            self.baza = baza
        self.endResetModel()


class FiltrProxy(QSortFilterProxyModel):
    """Szukaj w tekście + opcjonalnie tylko wiersze widoczne w podglądzie wyjazdu."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tekst = ""
        self.tylko_widoczne = False
        self.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)

    def ustaw(self, tekst: str | None = None, tylko_widoczne: bool | None = None) -> None:
        if tekst is not None: self.tekst = tekst.strip().lower()
        if tylko_widoczne is not None: self.tylko_widoczne = tylko_widoczne
        self.invalidateFilter()

    def filterAcceptsRow(self, row, parent):
        m: MatrycaModel = self.sourceModel()
        p = m.baza.pozycje[row]
        if self.tylko_widoczne and not p.widoczna(m.filtr):
            return False
        if self.tekst:
            return self.tekst in f"{p.kategoria} {p.nazwa} {p.uwaga}".lower()
        return True
