#!/usr/bin/env python3
import argparse
import hashlib
import os
import string
import sys

from PySide6.QtCore import QLocale, QPointF, QRectF, Qt, QThread, Signal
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

ALGORITHMS = {
    "MD5": ("md5", 32),
    "SHA-1": ("sha1", 40),
    "SHA-256": ("sha256", 64),
}
LENGTH_TO_ALGORITHM = {length: name for name, (_, length) in ALGORITHMS.items()}
CHUNK_SIZE = 1024 * 1024

GREEN = QColor("#2e9e44")
RED = QColor("#d93025")

TEXTS = {
    "en": {
        "window_title": "EasyChecksum",
        "drop_hint": "📂  Drop a file here\nor click to choose one",
        "file": "File:",
        "path_placeholder": "Path to file …",
        "browse": "Browse …",
        "dialog_title": "Choose file",
        "algorithm": "Algorithm:",
        "expected": "Expected:",
        "expected_placeholder": "Paste the expected checksum here …",
        "calculated": "Calculated:",
        "calculated_placeholder": "shown after checking",
        "copy": "Copy",
        "check": "Check",
        "calculating": "Calculating …",
        "invalid_chars": "⚠ The checksum contains invalid characters (allowed: 0–9, a–f).",
        "length_mismatch": "⚠ {length} characters – {algorithm} has {expected}.",
        "length_matches": " That length matches {other}.",
        "no_file": "No valid file selected.",
        "read_error": "Could not read the file: {error}",
        "only_calculated": "Checksum calculated – paste the expected one above to compare.",
        "match": "Checksum matches",
        "mismatch": "Checksum does NOT match",
    },
    "de": {
        "window_title": "Prüfsummen-Checker",
        "drop_hint": "📂  Datei hierher ziehen\noder klicken zum Auswählen",
        "file": "Datei:",
        "path_placeholder": "Pfad zur Datei …",
        "browse": "Durchsuchen …",
        "dialog_title": "Datei auswählen",
        "algorithm": "Verfahren:",
        "expected": "Erwartet:",
        "expected_placeholder": "Erwartete Prüfsumme hier einfügen …",
        "calculated": "Berechnet:",
        "calculated_placeholder": "wird nach dem Prüfen angezeigt",
        "copy": "Kopieren",
        "check": "Prüfen",
        "calculating": "Berechne …",
        "invalid_chars": "⚠ Die Prüfsumme enthält ungültige Zeichen (erlaubt: 0–9, a–f).",
        "length_mismatch": "⚠ {length} Zeichen – {algorithm} hat {expected}.",
        "length_matches": " Die Länge passt zu {other}.",
        "no_file": "Keine gültige Datei ausgewählt.",
        "read_error": "Datei konnte nicht gelesen werden: {error}",
        "only_calculated": "Prüfsumme berechnet – zum Vergleichen oben einfügen.",
        "match": "Prüfsumme korrekt",
        "mismatch": "Prüfsumme stimmt NICHT überein",
    },
}

language = "en"


def tr(key: str, **kwargs) -> str:
    return TEXTS[language][key].format(**kwargs)


def detect_language() -> str:
    locale = QLocale.system()
    languages = locale.uiLanguages() or [locale.name()]
    return "de" if languages[0].lower().startswith("de") else "en"


def normalize_checksum(text: str) -> str:
    text = text.strip()
    if "=" in text:
        text = text.rsplit("=", 1)[1]
    parts = text.split()
    return parts[0].lower() if parts else ""


def format_size(size: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024


class HashWorker(QThread):
    progress = Signal(int)
    done = Signal(str)
    failed = Signal(str)

    def __init__(self, path: str, algorithm: str):
        super().__init__()
        self.path = path
        self.algorithm = algorithm

    def run(self):
        try:
            digest = hashlib.new(self.algorithm)
            total = os.path.getsize(self.path)
            read = 0
            with open(self.path, "rb") as f:
                while chunk := f.read(CHUNK_SIZE):
                    if self.isInterruptionRequested():
                        return
                    digest.update(chunk)
                    read += len(chunk)
                    if total:
                        self.progress.emit(int(read * 100 / total))
            self.progress.emit(100)
            self.done.emit(digest.hexdigest())
        except OSError as e:
            self.failed.emit(str(e.strerror or e))


class DropZone(QFrame):
    file_chosen = Signal(str)
    clicked = Signal()

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setMinimumHeight(110)
        self.setCursor(Qt.PointingHandCursor)

        self.label = QLabel(tr("drop_hint"))
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        self._set_style(active=False)

    def _set_style(self, active: bool):
        border = "#3b82f6" if active else "#9aa0a6"
        background = "rgba(59,130,246,0.12)" if active else "transparent"
        self.setStyleSheet(
            f"DropZone {{ border: 2px dashed {border}; border-radius: 10px;"
            f" background: {background}; }}"
            "QLabel { font-size: 14px; }"
        )

    @staticmethod
    def _local_file(event):
        mime = event.mimeData()
        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile() and os.path.isfile(url.toLocalFile()):
                    return url.toLocalFile()
        return None

    def dragEnterEvent(self, event):
        if self._local_file(event):
            event.acceptProposedAction()
            self._set_style(active=True)
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._set_style(active=False)

    def dropEvent(self, event):
        self._set_style(active=False)
        path = self._local_file(event)
        if path:
            event.acceptProposedAction()
            self.file_chosen.emit(path)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()

    def show_file(self, path: str):
        name = os.path.basename(path)
        size = os.path.getsize(path) if os.path.isfile(path) else 0
        self.label.setText(f"📄  {name}\n{format_size(size)}")


class ResultIcon(QWidget):
    def __init__(self):
        super().__init__()
        self.state = None
        self.setFixedSize(72, 72)

    def set_state(self, state):
        self.state = state
        self.update()

    def paintEvent(self, event):
        if self.state is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        color = GREEN if self.state else RED
        r = QRectF(4, 4, self.width() - 8, self.height() - 8)

        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawEllipse(r)

        pen = QPen(Qt.white, 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        w, h, x, y = r.width(), r.height(), r.x(), r.y()
        if self.state:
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


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(tr("window_title"))
        self.setMinimumWidth(620)
        self.worker = None
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)

        self.drop_zone = DropZone()
        self.drop_zone.file_chosen.connect(self.set_file)
        self.drop_zone.clicked.connect(self.choose_file)

        self.path_field = QLineEdit()
        self.path_field.setPlaceholderText(tr("path_placeholder"))
        self.path_field.textChanged.connect(self.input_changed)
        self.browse_button = QPushButton(tr("browse"))
        self.browse_button.clicked.connect(self.choose_file)
        path_row = QHBoxLayout()
        path_row.addWidget(self.path_field, 1)
        path_row.addWidget(self.browse_button)

        self.algorithm_box = QComboBox()
        self.algorithm_box.addItems(ALGORITHMS.keys())
        self.algorithm_box.setCurrentText("SHA-256")
        self.algorithm_box.currentTextChanged.connect(self.input_changed)

        self.expected_field = QLineEdit()
        self.expected_field.setFont(mono)
        self.expected_field.setPlaceholderText(tr("expected_placeholder"))
        self.expected_field.setClearButtonEnabled(True)
        self.expected_field.textChanged.connect(self.input_changed)
        self.expected_field.returnPressed.connect(self.check)
        self.hint = QLabel("")
        self.hint.setStyleSheet("color: #b26a00;")

        self.check_button = QPushButton(tr("check"))
        self.check_button.setMinimumHeight(36)
        self.check_button.setDefault(True)
        self.check_button.clicked.connect(self.check)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setVisible(False)

        self.result_icon = ResultIcon()
        self.result_text = QLabel("")
        font = QFont()
        font.setPointSize(16)
        font.setBold(True)
        self.result_text.setFont(font)
        self.result_text.setWordWrap(True)
        result_row = QHBoxLayout()
        result_row.addWidget(self.result_icon)
        result_row.addWidget(self.result_text, 1)

        self.calculated_field = QLineEdit()
        self.calculated_field.setFont(mono)
        self.calculated_field.setReadOnly(True)
        self.calculated_field.setPlaceholderText(tr("calculated_placeholder"))
        self.copy_button = QPushButton(tr("copy"))
        self.copy_button.clicked.connect(
            lambda: QApplication.clipboard().setText(self.calculated_field.text())
        )
        calculated_row = QHBoxLayout()
        calculated_row.addWidget(self.calculated_field, 1)
        calculated_row.addWidget(self.copy_button)

        grid = QGridLayout()
        grid.addWidget(QLabel(tr("file")), 0, 0)
        grid.addLayout(path_row, 0, 1)
        grid.addWidget(QLabel(tr("algorithm")), 1, 0)
        grid.addWidget(self.algorithm_box, 1, 1, Qt.AlignLeft)
        grid.addWidget(QLabel(tr("expected")), 2, 0)
        grid.addWidget(self.expected_field, 2, 1)
        grid.addWidget(self.hint, 3, 1)
        grid.addWidget(QLabel(tr("calculated")), 4, 0)
        grid.addLayout(calculated_row, 4, 1)

        main = QVBoxLayout()
        main.setContentsMargins(18, 18, 18, 18)
        main.setSpacing(12)
        main.addWidget(self.drop_zone)
        main.addLayout(grid)
        main.addWidget(self.check_button)
        main.addWidget(self.progress)
        main.addLayout(result_row)

        central = QWidget()
        central.setLayout(main)
        self.setCentralWidget(central)

    def choose_file(self):
        start = os.path.dirname(self.path_field.text()) or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(self, tr("dialog_title"), start)
        if path:
            self.set_file(path)

    def set_file(self, path: str):
        self.path_field.setText(path)
        self.drop_zone.show_file(path)

    def input_changed(self, *_):
        self.result_icon.set_state(None)
        self.result_text.setText("")
        self.calculated_field.clear()
        self.update_hint()

    def update_hint(self):
        expected = normalize_checksum(self.expected_field.text())
        name = self.algorithm_box.currentText()
        expected_length = ALGORITHMS[name][1]
        if not expected:
            self.hint.setText("")
        elif any(c not in string.hexdigits for c in expected):
            self.hint.setText(tr("invalid_chars"))
        elif len(expected) != expected_length:
            text = tr("length_mismatch", length=len(expected), algorithm=name, expected=expected_length)
            other = LENGTH_TO_ALGORITHM.get(len(expected))
            if other:
                text += tr("length_matches", other=other)
            self.hint.setText(text)
        else:
            self.hint.setText("")

    def check(self):
        if self.worker and self.worker.isRunning():
            return
        path = os.path.expanduser(self.path_field.text().strip())
        if not os.path.isfile(path):
            self.show_result(False, tr("no_file"))
            return
        self.drop_zone.show_file(path)

        algorithm = ALGORITHMS[self.algorithm_box.currentText()][0]
        self.check_button.setEnabled(False)
        self.check_button.setText(tr("calculating"))
        self.progress.setValue(0)
        self.progress.setVisible(True)
        self.result_icon.set_state(None)
        self.result_text.setText("")

        self.worker = HashWorker(path, algorithm)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.done.connect(self.calculation_done)
        self.worker.failed.connect(self.calculation_failed)
        self.worker.finished.connect(self.worker_finished)
        self.worker.start()

    def calculation_done(self, actual: str):
        self.calculated_field.setText(actual)
        self.calculated_field.setCursorPosition(0)
        expected = normalize_checksum(self.expected_field.text())
        if not expected:
            self.result_icon.set_state(None)
            self.result_text.setStyleSheet("")
            self.result_text.setText(tr("only_calculated"))
        elif expected == actual:
            self.show_result(True, tr("match"))
        else:
            self.show_result(False, tr("mismatch"))

    def calculation_failed(self, error: str):
        self.show_result(False, tr("read_error", error=error))

    def worker_finished(self):
        self.check_button.setEnabled(True)
        self.check_button.setText(tr("check"))
        self.progress.setVisible(False)

    def show_result(self, ok: bool, text: str):
        self.result_icon.set_state(ok)
        color = GREEN if ok else RED
        self.result_text.setStyleSheet(f"color: {color.name()};")
        self.result_text.setText(text)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        super().closeEvent(event)


def main():
    global language
    parser = argparse.ArgumentParser(description="Verify file checksums (MD5, SHA-1, SHA-256).")
    parser.add_argument("file", nargs="?", help="file to check")
    parser.add_argument("--lang", choices=sorted(TEXTS), help="interface language (default: system language)")
    args, qt_args = parser.parse_known_args()

    app = QApplication([sys.argv[0], *qt_args])
    language = args.lang or detect_language()
    app.setApplicationName(tr("window_title"))

    window = MainWindow()
    if args.file and os.path.isfile(args.file):
        window.set_file(os.path.abspath(args.file))
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
