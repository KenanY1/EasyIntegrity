#!/usr/bin/env python3
import hashlib
import os
import string
import sys

from PySide6.QtCore import QPointF, QRectF, Qt, QThread, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

VERFAHREN = {
    "MD5": ("md5", 32),
    "SHA-1": ("sha1", 40),
    "SHA-256": ("sha256", 64),
}
LAENGE_ZU_VERFAHREN = {laenge: name for name, (_, laenge) in VERFAHREN.items()}
BLOCKGROESSE = 1024 * 1024

GRUEN = QColor("#2e9e44")
ROT = QColor("#d93025")


def normalisiere_pruefsumme(text: str) -> str:
    text = text.strip()
    if "=" in text:
        text = text.rsplit("=", 1)[1]
    teile = text.split()
    return teile[0].lower() if teile else ""


class HashWorker(QThread):
    fortschritt = Signal(int)
    fertig = Signal(str)
    fehler = Signal(str)

    def __init__(self, pfad: str, algorithmus: str):
        super().__init__()
        self.pfad = pfad
        self.algorithmus = algorithmus

    def run(self):
        try:
            h = hashlib.new(self.algorithmus)
            groesse = os.path.getsize(self.pfad)
            gelesen = 0
            with open(self.pfad, "rb") as f:
                while block := f.read(BLOCKGROESSE):
                    if self.isInterruptionRequested():
                        return
                    h.update(block)
                    gelesen += len(block)
                    if groesse:
                        self.fortschritt.emit(int(gelesen * 100 / groesse))
            self.fortschritt.emit(100)
            self.fertig.emit(h.hexdigest())
        except OSError as e:
            self.fehler.emit(f"Datei konnte nicht gelesen werden: {e.strerror or e}")


class DropZone(QFrame):
    datei_gewaehlt = Signal(str)
    geklickt = Signal()

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setMinimumHeight(110)
        self.setCursor(Qt.PointingHandCursor)

        self.label = QLabel("📂  Datei hierher ziehen\noder klicken zum Auswählen")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        self._stil(aktiv=False)

    def _stil(self, aktiv: bool):
        rahmen = "#3b82f6" if aktiv else "#9aa0a6"
        hintergrund = "rgba(59,130,246,0.12)" if aktiv else "transparent"
        self.setStyleSheet(
            f"DropZone {{ border: 2px dashed {rahmen}; border-radius: 10px;"
            f" background: {hintergrund}; }}"
            "QLabel { font-size: 14px; }"
        )

    @staticmethod
    def _lokale_datei(event):
        mime = event.mimeData()
        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile() and os.path.isfile(url.toLocalFile()):
                    return url.toLocalFile()
        return None

    def dragEnterEvent(self, event):
        if self._lokale_datei(event):
            event.acceptProposedAction()
            self._stil(aktiv=True)
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._stil(aktiv=False)

    def dropEvent(self, event):
        self._stil(aktiv=False)
        pfad = self._lokale_datei(event)
        if pfad:
            event.acceptProposedAction()
            self.datei_gewaehlt.emit(pfad)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.geklickt.emit()

    def zeige_datei(self, pfad: str):
        name = os.path.basename(pfad)
        groesse = os.path.getsize(pfad) if os.path.isfile(pfad) else 0
        self.label.setText(f"📄  {name}\n{format_groesse(groesse)}")


def format_groesse(byte: int) -> str:
    for einheit in ("B", "KB", "MB", "GB", "TB"):
        if byte < 1024 or einheit == "TB":
            return f"{byte:.0f} {einheit}" if einheit == "B" else f"{byte:.1f} {einheit}"
        byte /= 1024


class ErgebnisSymbol(QWidget):
    def __init__(self):
        super().__init__()
        self.zustand = None
        self.setFixedSize(72, 72)

    def setze(self, zustand):
        self.zustand = zustand
        self.update()

    def paintEvent(self, event):
        if self.zustand is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        farbe = GRUEN if self.zustand else ROT
        r = QRectF(4, 4, self.width() - 8, self.height() - 8)

        p.setPen(Qt.NoPen)
        p.setBrush(farbe)
        p.drawEllipse(r)

        stift = QPen(Qt.white, 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        p.setPen(stift)
        p.setBrush(Qt.NoBrush)
        w, h, x, y = r.width(), r.height(), r.x(), r.y()
        if self.zustand:
            p.drawPolyline([
                QPointF(x + w * 0.27, y + h * 0.52),
                QPointF(x + w * 0.44, y + h * 0.68),
                QPointF(x + w * 0.74, y + h * 0.34),
            ])
        else:
            a, b = 0.32, 0.68
            p.drawLine(QPointF(x + w * a, y + h * a), QPointF(x + w * b, y + h * b))
            p.drawLine(QPointF(x + w * b, y + h * a), QPointF(x + w * a, y + h * b))
        p.end()


class Hauptfenster(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Prüfsummen-Checker")
        self.setMinimumWidth(620)
        self.worker = None
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)

        self.dropzone = DropZone()
        self.dropzone.datei_gewaehlt.connect(self.setze_datei)
        self.dropzone.geklickt.connect(self.datei_auswaehlen)

        self.pfad_feld = QLineEdit()
        self.pfad_feld.setPlaceholderText("Pfad zur Datei …")
        self.pfad_feld.textChanged.connect(self.eingabe_geaendert)
        self.durchsuchen_btn = QPushButton("Durchsuchen …")
        self.durchsuchen_btn.clicked.connect(self.datei_auswaehlen)
        pfad_zeile = QHBoxLayout()
        pfad_zeile.addWidget(self.pfad_feld, 1)
        pfad_zeile.addWidget(self.durchsuchen_btn)

        self.verfahren_box = QComboBox()
        self.verfahren_box.addItems(VERFAHREN.keys())
        self.verfahren_box.setCurrentText("SHA-256")
        self.verfahren_box.currentTextChanged.connect(self.eingabe_geaendert)

        self.soll_feld = QLineEdit()
        self.soll_feld.setFont(mono)
        self.soll_feld.setPlaceholderText("Erwartete Prüfsumme hier einfügen …")
        self.soll_feld.setClearButtonEnabled(True)
        self.soll_feld.textChanged.connect(self.eingabe_geaendert)
        self.soll_feld.returnPressed.connect(self.pruefen)
        self.hinweis = QLabel("")
        self.hinweis.setStyleSheet("color: #b26a00;")

        self.pruefen_btn = QPushButton("Prüfen")
        self.pruefen_btn.setMinimumHeight(36)
        self.pruefen_btn.setDefault(True)
        self.pruefen_btn.clicked.connect(self.pruefen)
        self.fortschritt = QProgressBar()
        self.fortschritt.setRange(0, 100)
        self.fortschritt.setVisible(False)

        self.symbol = ErgebnisSymbol()
        self.ergebnis_text = QLabel("")
        f = QFont()
        f.setPointSize(16)
        f.setBold(True)
        self.ergebnis_text.setFont(f)
        self.ergebnis_text.setWordWrap(True)
        ergebnis_zeile = QHBoxLayout()
        ergebnis_zeile.addWidget(self.symbol)
        ergebnis_zeile.addWidget(self.ergebnis_text, 1)

        self.ist_feld = QLineEdit()
        self.ist_feld.setFont(mono)
        self.ist_feld.setReadOnly(True)
        self.ist_feld.setPlaceholderText("wird nach dem Prüfen angezeigt")
        self.kopieren_btn = QPushButton("Kopieren")
        self.kopieren_btn.clicked.connect(
            lambda: QApplication.clipboard().setText(self.ist_feld.text())
        )
        ist_zeile = QHBoxLayout()
        ist_zeile.addWidget(self.ist_feld, 1)
        ist_zeile.addWidget(self.kopieren_btn)

        raster = QGridLayout()
        raster.addWidget(QLabel("Datei:"), 0, 0)
        raster.addLayout(pfad_zeile, 0, 1)
        raster.addWidget(QLabel("Verfahren:"), 1, 0)
        raster.addWidget(self.verfahren_box, 1, 1, Qt.AlignLeft)
        raster.addWidget(QLabel("Erwartet:"), 2, 0)
        raster.addWidget(self.soll_feld, 2, 1)
        raster.addWidget(self.hinweis, 3, 1)
        raster.addWidget(QLabel("Berechnet:"), 4, 0)
        raster.addLayout(ist_zeile, 4, 1)

        haupt = QVBoxLayout()
        haupt.setContentsMargins(18, 18, 18, 18)
        haupt.setSpacing(12)
        haupt.addWidget(self.dropzone)
        haupt.addLayout(raster)
        haupt.addWidget(self.pruefen_btn)
        haupt.addWidget(self.fortschritt)
        haupt.addLayout(ergebnis_zeile)

        zentrale = QWidget()
        zentrale.setLayout(haupt)
        self.setCentralWidget(zentrale)

    def datei_auswaehlen(self):
        start = os.path.dirname(self.pfad_feld.text()) or os.path.expanduser("~")
        pfad, _ = QFileDialog.getOpenFileName(self, "Datei auswählen", start)
        if pfad:
            self.setze_datei(pfad)

    def setze_datei(self, pfad: str):
        self.pfad_feld.setText(pfad)
        self.dropzone.zeige_datei(pfad)

    def eingabe_geaendert(self, *_):
        self.symbol.setze(None)
        self.ergebnis_text.setText("")
        self.ist_feld.clear()
        self.aktualisiere_hinweis()

    def aktualisiere_hinweis(self):
        soll = normalisiere_pruefsumme(self.soll_feld.text())
        name = self.verfahren_box.currentText()
        if not soll:
            self.hinweis.setText("")
        elif any(c not in string.hexdigits for c in soll):
            self.hinweis.setText("⚠ Die Prüfsumme enthält ungültige Zeichen (erlaubt: 0–9, a–f).")
        elif len(soll) != VERFAHREN[name][1]:
            passend = LAENGE_ZU_VERFAHREN.get(len(soll))
            text = f"⚠ {len(soll)} Zeichen – {name} hat {VERFAHREN[name][1]}."
            if passend:
                text += f" Die Länge passt zu {passend}."
            self.hinweis.setText(text)
        else:
            self.hinweis.setText("")

    def pruefen(self):
        if self.worker and self.worker.isRunning():
            return
        pfad = os.path.expanduser(self.pfad_feld.text().strip())
        if not os.path.isfile(pfad):
            self.zeige_ergebnis(False, "Keine gültige Datei ausgewählt.")
            return
        self.dropzone.zeige_datei(pfad)

        algo = VERFAHREN[self.verfahren_box.currentText()][0]
        self.pruefen_btn.setEnabled(False)
        self.pruefen_btn.setText("Berechne …")
        self.fortschritt.setValue(0)
        self.fortschritt.setVisible(True)
        self.symbol.setze(None)
        self.ergebnis_text.setText("")

        self.worker = HashWorker(pfad, algo)
        self.worker.fortschritt.connect(self.fortschritt.setValue)
        self.worker.fertig.connect(self.berechnung_fertig)
        self.worker.fehler.connect(self.berechnung_fehler)
        self.worker.finished.connect(self.worker_beendet)
        self.worker.start()

    def berechnung_fertig(self, ist: str):
        self.ist_feld.setText(ist)
        soll = normalisiere_pruefsumme(self.soll_feld.text())
        if not soll:
            self.symbol.setze(None)
            self.ergebnis_text.setStyleSheet("")
            self.ergebnis_text.setText("Prüfsumme berechnet – zum Vergleichen oben einfügen.")
        elif soll == ist:
            self.zeige_ergebnis(True, "Prüfsumme korrekt")
        else:
            self.zeige_ergebnis(False, "Prüfsumme stimmt NICHT überein")

    def berechnung_fehler(self, meldung: str):
        self.zeige_ergebnis(False, meldung)

    def worker_beendet(self):
        self.pruefen_btn.setEnabled(True)
        self.pruefen_btn.setText("Prüfen")
        self.fortschritt.setVisible(False)

    def zeige_ergebnis(self, ok: bool, text: str):
        self.symbol.setze(ok)
        farbe = GRUEN if ok else ROT
        self.ergebnis_text.setStyleSheet(f"color: {farbe.name()};")
        self.ergebnis_text.setText(text)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Prüfsummen-Checker")
    fenster = Hauptfenster()
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        fenster.setze_datei(os.path.abspath(sys.argv[1]))
    fenster.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
