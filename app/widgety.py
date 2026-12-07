"""Delegaty i stan odhaczeń — elementy niezależne od układu okien."""
from __future__ import annotations

import json
from pathlib import Path

from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics
from PyQt6.QtWidgets import (QApplication, QComboBox, QHeaderView, QStyle, QStyledItemDelegate, QStyleOptionHeader,
                             QStyleOptionViewItem)

from .table_model import KOL_STALE, MatrycaModel

ROLA_ID, ROLA_UWAGA = Qt.ItemDataRole.UserRole, Qt.ItemDataRole.UserRole + 1
AKCENT = "#EF7C00"


class KategoriaDelegate(QStyledItemDelegate):
    def __init__(self, model: MatrycaModel, parent=None):
        super().__init__(parent)
        self.model = model

    def createEditor(self, parent, option, index):
        cb = QComboBox(parent)
        cb.setEditable(True)
        cb.addItems(self.model.baza.kategorie)
        return cb

    def setEditorData(self, editor, index):
        editor.setCurrentText(index.data(Qt.ItemDataRole.EditRole) or "")

    def setModelData(self, editor, model, index):
        model.setData(index, editor.currentText(), Qt.ItemDataRole.EditRole)


class PionowyNaglowek(QHeaderView):
    """Nagłówek poziomy tabeli bazy: kolumny checkbox (tagi, Zawsze, Zagranica, noclegi) mają pełny tekst
    obrócony o 90° (czytany od dołu), żeby wąskie kolumny nie rozjeżdżały tabeli na boki."""

    MARGINES = 6
    MAKS_WYS = 190

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)

    def _tekst(self, col: int) -> str:
        m = self.model()
        return str(m.headerData(col, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole) or "") if m else ""

    def _wys_pion(self) -> int:
        m = self.model()
        if not m: return 0
        fm = self.fontMetrics()
        maks = max((fm.horizontalAdvance(self._tekst(c)) for c in range(KOL_STALE, m.columnCount())), default=0)
        return min(maks + 2 * self.MARGINES, self.MAKS_WYS) if maks else 0

    def sizeHint(self) -> QSize:
        s = super().sizeHint()
        return QSize(s.width(), max(s.height(), self._wys_pion()))

    def sectionSizeFromContents(self, logicalIndex: int) -> QSize:
        s = super().sectionSizeFromContents(logicalIndex)
        if logicalIndex >= KOL_STALE:
            return QSize(self.fontMetrics().height() + 10, self._wys_pion())
        return s

    def paintSection(self, painter, rect, logicalIndex):
        if logicalIndex < KOL_STALE or not rect.isValid():
            return super().paintSection(painter, rect, logicalIndex)
        opt = QStyleOptionHeader()
        try:
            self.initStyleOptionForIndex(opt, logicalIndex)
        except AttributeError:                       # starsze PyQt6
            self.initStyleOption(opt)
            opt.section = logicalIndex
        opt.rect = rect
        opt.text = ""
        painter.save()
        self.style().drawControl(QStyle.ControlElement.CE_Header, opt, painter, self)
        painter.restore()
        tekst = self._tekst(logicalIndex)
        if not tekst: return
        painter.save()
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.translate(rect.left(), rect.bottom())
        painter.rotate(-90)                          # oś X w górę: tekst czytany od dołu do góry
        r = QRect(0, 0, rect.height(), rect.width()).adjusted(self.MARGINES, 0, -2, 0)
        fm = painter.fontMetrics()
        painter.drawText(r, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                         fm.elidedText(tekst, Qt.TextElideMode.ElideRight, r.width()))
        painter.restore()


class PozycjaDelegate(QStyledItemDelegate):
    """Pozycja w podglądzie jak na telefonie: nazwa, pod nią uwaga mniejszą szarą czcionką."""

    SZARY = QColor("#6B7683")

    def _fonty(self, opt):
        f2 = QFont(opt.font); f2.setPointSizeF(max(opt.font.pointSizeF() * 0.88, 7.0))
        return QFontMetrics(opt.font), f2, QFontMetrics(f2)

    def sizeHint(self, option, index):
        s = super().sizeHint(option, index)
        if index.data(ROLA_UWAGA):
            fm1, _, fm2 = self._fonty(option)
            s.setHeight(fm1.height() + fm2.height() + 6)
        else:
            s.setHeight(s.height() + 2)
        return s

    def paint(self, painter, option, index):
        if index.data(ROLA_ID) is None:                     # kategoria — standardowo
            return super().paint(painter, option, index)
        uwaga = index.data(ROLA_UWAGA) or ""
        st = index.data(Qt.ItemDataRole.CheckStateRole)
        odh = st is not None and Qt.CheckState(st) == Qt.CheckState.Checked
        opt = QStyleOptionViewItem(option); self.initStyleOption(opt, index); opt.text = ""
        style = opt.widget.style() if opt.widget else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)   # tło + checkbox
        r = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, opt.widget).adjusted(2, 2, -3, -2)
        fm1, f2, fm2 = self._fonty(opt)
        f1 = QFont(opt.font); f1.setStrikeOut(odh)
        kolor = self.SZARY if odh else opt.palette.text().color()
        wyr = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        painter.save()
        painter.setFont(f1); painter.setPen(kolor)
        if uwaga:
            painter.drawText(QRect(r.left(), r.top(), r.width(), fm1.height()), wyr,
                             fm1.elidedText(index.data(), Qt.TextElideMode.ElideRight, r.width()))
            painter.setFont(f2); painter.setPen(self.SZARY)
            painter.drawText(QRect(r.left(), r.top() + fm1.height(), r.width(), fm2.height()), wyr,
                             fm2.elidedText(uwaga, Qt.TextElideMode.ElideRight, r.width()))
        else:
            painter.drawText(r, wyr, fm1.elidedText(index.data(), Qt.TextElideMode.ElideRight, r.width()))
        painter.restore()


class Odhaczenia:
    """Stan odhaczeń list pakowanych z PC: dane/odhaczenia.json, klucz = sport|zagr|nocleg|tytuł."""

    def __init__(self, sciezka: Path | None, d: dict[str, list[str]] | None = None):
        """sciezka=None (brak otwartej bazy): stan tylko w pamięci, nic nie zapisuje. `d` = stan do przeniesienia
        (Zapisz jako… — odhaczenia idą razem z bazą do nowego katalogu)."""
        self.sciezka = sciezka
        self.d: dict[str, list[str]] = dict(d) if d else {}
        if sciezka is not None and d is None:
            try:
                self.d = json.loads(sciezka.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass

    def zbior(self, klucz: str) -> set[str]:
        return set(self.d.get(klucz, []))

    def ustaw(self, klucz: str, pid: str, odh: bool) -> None:
        z = self.zbior(klucz)
        (z.add if odh else z.discard)(pid)
        if z: self.d[klucz] = sorted(z)
        else: self.d.pop(klucz, None)

    def wyczysc(self, klucz: str) -> None:
        self.d.pop(klucz, None)

    def zapisz(self) -> None:
        if self.sciezka is None: return
        try:
            self.sciezka.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass
