#!/usr/bin/env python3
import argparse
import hashlib
import os
import re
import shutil
import string
import subprocess
import sys
from datetime import datetime
from urllib.parse import unquote

from PySide6.QtCore import QPointF, QRectF, Qt, QThread, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPen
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
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTabWidget,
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
APP_NAME = "EasyIntegrity"

GPG_LOCATIONS = (
    "/opt/homebrew/bin/gpg",
    "/usr/local/bin/gpg",
    "/usr/local/MacGPG2/bin/gpg",
    "/usr/local/MacGPG2/bin/gpg2",
    "/usr/local/bin/gpg2",
    "/opt/local/bin/gpg",
    "/usr/bin/gpg",
)
SIGNATURE_EXTENSIONS = (".asc", ".sig", ".gpg")
GPG_VERSION = re.compile(r"^gpg \((GnuPG[^)]*)\) (\d+)(\.\S+)")

GREEN = QColor("#2e9e44")
RED = QColor("#d93025")
ORANGE = QColor("#e37400")


def resource_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def normalize_checksum(text: str) -> str:
    text = text.strip()
    if "=" in text:
        text = text.rsplit("=", 1)[1]
    parts = text.split()
    return parts[0].lower() if parts else ""


def normalize_fingerprint(text: str) -> str:
    text = "".join(text.split()).upper()
    if text.startswith("0X"):
        text = text[2:]
    return text


def format_fingerprint(fpr: str) -> str:
    groups = [fpr[i:i + 4] for i in range(0, len(fpr), 4)]
    half = len(groups) // 2
    return " ".join(groups[:half]) + "  " + " ".join(groups[half:])


def set_hint(label: QLabel, text: str):
    label.setText(text)
    label.setVisible(bool(text))


def format_size(size: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024


def subprocess_env() -> dict:
    env = dict(os.environ)
    if getattr(sys, "frozen", False):
        for var in ("LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"):
            original = env.get(var + "_ORIG")
            if original is not None:
                env[var] = original
            else:
                env.pop(var, None)
    env["LC_ALL"] = "C"
    return env


def find_gpg():
    candidates = [shutil.which("gpg"), shutil.which("gpg2"), *GPG_LOCATIONS]
    seen = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        if not (os.path.isfile(candidate) and os.access(candidate, os.X_OK)):
            continue
        try:
            result = subprocess.run(
                [candidate, "--version"],
                capture_output=True, text=True, timeout=10, env=subprocess_env(),
            )
        except (OSError, subprocess.SubprocessError):
            continue
        first_line = result.stdout.splitlines()[0] if result.stdout else ""
        match = GPG_VERSION.match(first_line)
        if result.returncode == 0 and match and int(match.group(2)) >= 2:
            return candidate, f"{match.group(1)} {match.group(2)}{match.group(3)}"
    return None, None


def parse_status(output: str) -> dict:
    status = {}
    for line in output.splitlines():
        if line.startswith("[GNUPG:] "):
            parts = line[len("[GNUPG:] "):].split(" ")
            status.setdefault(parts[0], []).append(parts[1:])
    return status


def format_timestamp(value: str) -> str:
    try:
        if "T" in value:
            return datetime.strptime(value, "%Y%m%dT%H%M%S").strftime("%Y-%m-%d %H:%M")
        return datetime.fromtimestamp(int(value)).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return value


def interpret_verification(status: dict, stderr: str, expected: str):
    def signer(keyword):
        parts = status[keyword][0]
        return unquote(" ".join(parts[1:])) if len(parts) > 1 else parts[0]

    if "BADSIG" in status:
        return False, "Signature is BAD", (
            f"Signed by: {signer('BADSIG')}\n\n"
            "The file was modified or does not belong to this signature. Do not use it."
        )

    no_key = status.get("NO_PUBKEY") or [e for e in status.get("ERRSIG", []) if len(e) > 5 and e[5] == "9"]
    if no_key:
        key_id = no_key[0][0]
        return "warn", "Public key missing", (
            f"The signature was made with key {key_id}, which is not in your keyring.\n\n"
            "Get the publisher's public key from their official website, import it with "
            "“Import key file …” or “Paste key”, and verify again."
        )

    if "REVKEYSIG" in status:
        return False, "The signing key has been REVOKED", (
            f"Signed by: {signer('REVKEYSIG')}\n\n"
            "The publisher has withdrawn this key. Do not trust this signature."
        )

    good = next((k for k in ("GOODSIG", "EXPKEYSIG", "EXPSIG") if k in status), None)
    if good and "VALIDSIG" in status:
        valid = status["VALIDSIG"][0]
        signing_fpr = valid[0].upper()
        primary_fpr = valid[9].upper() if len(valid) > 9 else signing_fpr
        lines = [
            f"Signed by:   {signer(good)}",
            f"Signed on:   {format_timestamp(valid[2])}",
            f"Primary key: {format_fingerprint(primary_fpr)}",
        ]
        if signing_fpr != primary_fpr:
            lines.append(f"Subkey:      {format_fingerprint(signing_fpr)}")
        details = "\n".join(lines)
        expired = good != "GOODSIG"

        if not expected:
            return "warn", "Signature valid – compare the fingerprint", (
                details + "\n\nPaste the fingerprint from the publisher's website above "
                "to confirm that this is really their key."
            )
        if expected in (primary_fpr, signing_fpr):
            if expired:
                return "warn", "Signature valid, but the key has expired", details
            return True, "Signature valid – fingerprint matches", details
        return False, "Signature from a DIFFERENT key", (
            details + "\n\nThe file is signed, but not with the key you expected. "
            "Do not use it unless you know why the key differs."
        )

    message = next((line for line in reversed(stderr.splitlines()) if line.strip()), "")
    if "NODATA" in status:
        return False, "No valid signature found", "The signature file is empty or not an OpenPGP signature."
    return False, "Verification failed", message.removeprefix("gpg: ")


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


class GpgWorker(QThread):
    done = Signal(int, str, str)

    def __init__(self, command: list, stdin: bytes = b""):
        super().__init__()
        self.command = command
        self.stdin = stdin

    def run(self):
        try:
            result = subprocess.run(
                self.command, input=self.stdin, capture_output=True, env=subprocess_env(),
            )
            self.done.emit(
                result.returncode,
                result.stdout.decode("utf-8", "replace"),
                result.stderr.decode("utf-8", "replace"),
            )
        except OSError as e:
            self.done.emit(-1, "", f"gpg: {e.strerror or e}")


class DropZone(QFrame):
    file_chosen = Signal(str)
    clicked = Signal()

    def __init__(self, hint: str = "📂  Drop a file here\nor click to choose one"):
        super().__init__()
        self.setAcceptDrops(True)
        self.setMinimumHeight(110)
        self.setCursor(Qt.PointingHandCursor)

        self.label = QLabel(hint)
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
        if self.isEnabled() and self._local_file(event):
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
        color = ORANGE if self.state == "warn" else GREEN if self.state else RED
        r = QRectF(4, 4, self.width() - 8, self.height() - 8)

        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawEllipse(r)

        pen = QPen(Qt.white, 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        w, h, x, y = r.width(), r.height(), r.x(), r.y()
        if self.state == "warn":
            p.drawLine(QPointF(x + w * 0.5, y + h * 0.26), QPointF(x + w * 0.5, y + h * 0.58))
            p.drawPoint(QPointF(x + w * 0.5, y + h * 0.75))
        elif self.state:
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


def result_font() -> QFont:
    font = QFont()
    font.setPointSize(16)
    font.setBold(True)
    return font


def state_color(state) -> QColor:
    return ORANGE if state == "warn" else GREEN if state else RED


class ChecksumTab(QWidget):
    def __init__(self):
        super().__init__()
        self.worker = None
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)

        self.drop_zone = DropZone()
        self.drop_zone.file_chosen.connect(self.set_file)
        self.drop_zone.clicked.connect(self.choose_file)

        self.path_field = QLineEdit()
        self.path_field.setPlaceholderText("Path to file …")
        self.path_field.textChanged.connect(self.input_changed)
        self.browse_button = QPushButton("Browse …")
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
        self.expected_field.setPlaceholderText("Paste the expected checksum here …")
        self.expected_field.setClearButtonEnabled(True)
        self.expected_field.textChanged.connect(self.input_changed)
        self.expected_field.returnPressed.connect(self.check)
        self.hint = QLabel("")
        self.hint.setStyleSheet("color: #b26a00;")
        self.hint.setWordWrap(True)
        self.hint.setVisible(False)

        self.check_button = QPushButton("Check")
        self.check_button.setMinimumHeight(36)
        self.check_button.setDefault(True)
        self.check_button.clicked.connect(self.check)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setVisible(False)

        self.result_icon = ResultIcon()
        self.result_text = QLabel("")
        self.result_text.setFont(result_font())
        self.result_text.setWordWrap(True)
        result_row = QHBoxLayout()
        result_row.addWidget(self.result_icon)
        result_row.addWidget(self.result_text, 1)

        self.calculated_field = QLineEdit()
        self.calculated_field.setFont(mono)
        self.calculated_field.setReadOnly(True)
        self.calculated_field.setPlaceholderText("shown after checking")
        self.copy_button = QPushButton("Copy")
        self.copy_button.clicked.connect(
            lambda: QApplication.clipboard().setText(self.calculated_field.text())
        )
        calculated_row = QHBoxLayout()
        calculated_row.addWidget(self.calculated_field, 1)
        calculated_row.addWidget(self.copy_button)

        grid = QGridLayout()
        grid.addWidget(QLabel("File:"), 0, 0)
        grid.addLayout(path_row, 0, 1)
        grid.addWidget(QLabel("Algorithm:"), 1, 0)
        grid.addWidget(self.algorithm_box, 1, 1, Qt.AlignLeft)
        grid.addWidget(QLabel("Expected:"), 2, 0)
        grid.addWidget(self.expected_field, 2, 1)
        grid.addWidget(self.hint, 3, 1)
        grid.addWidget(QLabel("Calculated:"), 4, 0)
        grid.addLayout(calculated_row, 4, 1)

        main = QVBoxLayout(self)
        main.setContentsMargins(18, 18, 18, 18)
        main.setSpacing(12)
        main.addWidget(self.drop_zone)
        main.addLayout(grid)
        main.addWidget(self.check_button)
        main.addWidget(self.progress)
        main.addLayout(result_row)
        main.addStretch(1)

    def choose_file(self):
        start = os.path.dirname(self.path_field.text()) or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(self, "Choose file", start)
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
            set_hint(self.hint, "")
        elif any(c not in string.hexdigits for c in expected):
            set_hint(self.hint, "⚠ The checksum contains invalid characters (allowed: 0–9, a–f).")
        elif len(expected) != expected_length:
            text = f"⚠ {len(expected)} characters – {name} has {expected_length}."
            other = LENGTH_TO_ALGORITHM.get(len(expected))
            if other:
                text += f" That length matches {other}."
            set_hint(self.hint, text)
        else:
            set_hint(self.hint, "")

    def check(self):
        if self.worker and self.worker.isRunning():
            return
        path = os.path.expanduser(self.path_field.text().strip())
        if not os.path.isfile(path):
            self.show_result(False, "No valid file selected.")
            return
        self.drop_zone.show_file(path)

        algorithm = ALGORITHMS[self.algorithm_box.currentText()][0]
        self.check_button.setEnabled(False)
        self.check_button.setText("Calculating …")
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
            self.result_text.setText("Checksum calculated – paste the expected one above to compare.")
        elif expected == actual:
            self.show_result(True, "Checksum matches")
        else:
            self.show_result(False, "Checksum does NOT match")

    def calculation_failed(self, error: str):
        self.show_result(False, f"Could not read the file: {error}")

    def worker_finished(self):
        self.check_button.setEnabled(True)
        self.check_button.setText("Check")
        self.progress.setVisible(False)

    def show_result(self, state, text: str):
        self.result_icon.set_state(state)
        self.result_text.setStyleSheet(f"color: {state_color(state).name()};")
        self.result_text.setText(text)

    def stop(self):
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()


class SignatureTab(QWidget):
    def __init__(self):
        super().__init__()
        self.gpg = None
        self.worker = None
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)

        self.banner = QFrame()
        self.banner.setStyleSheet(
            "QFrame { background: rgba(227,116,0,0.12); border: 1px solid #e37400;"
            " border-radius: 8px; } QLabel { border: none; background: transparent; }"
        )
        banner_text = QLabel(
            "<b>GnuPG (gpg) was not found.</b><br>"
            "Install GnuPG to verify signatures:<br>"
            "macOS: <a href='https://gpgtools.org'>GPG Suite</a> or <code>brew install gnupg</code><br>"
            "Linux: the <code>gnupg</code> package of your distribution"
        )
        banner_text.setOpenExternalLinks(True)
        banner_text.setWordWrap(True)
        self.retry_button = QPushButton("Check again")
        self.retry_button.clicked.connect(self.detect_gpg)
        banner_layout = QHBoxLayout(self.banner)
        banner_layout.addWidget(banner_text, 1)
        banner_layout.addWidget(self.retry_button, 0, Qt.AlignTop)

        self.content = QWidget()

        self.drop_zone = DropZone("🔏  Drop a file or its signature here\nor click to choose one")
        self.drop_zone.file_chosen.connect(self.set_file)
        self.drop_zone.clicked.connect(self.choose_file)

        self.path_field = QLineEdit()
        self.path_field.setPlaceholderText("Path to file …")
        self.path_field.textChanged.connect(self.input_changed)
        browse_button = QPushButton("Browse …")
        browse_button.clicked.connect(self.choose_file)
        path_row = QHBoxLayout()
        path_row.addWidget(self.path_field, 1)
        path_row.addWidget(browse_button)

        self.signature_field = QLineEdit()
        self.signature_field.setPlaceholderText("Path to signature (.asc / .sig) …")
        self.signature_field.textChanged.connect(self.input_changed)
        signature_button = QPushButton("Browse …")
        signature_button.clicked.connect(self.choose_signature)
        signature_row = QHBoxLayout()
        signature_row.addWidget(self.signature_field, 1)
        signature_row.addWidget(signature_button)

        self.fingerprint_field = QLineEdit()
        self.fingerprint_field.setFont(mono)
        self.fingerprint_field.setPlaceholderText("Fingerprint from the publisher's website …")
        self.fingerprint_field.setClearButtonEnabled(True)
        self.fingerprint_field.textChanged.connect(self.input_changed)
        self.fingerprint_field.returnPressed.connect(self.verify)
        self.hint = QLabel("")
        self.hint.setStyleSheet("color: #b26a00;")
        self.hint.setWordWrap(True)
        self.hint.setVisible(False)

        import_file_button = QPushButton("Import key file …")
        import_file_button.clicked.connect(self.import_key_file)
        paste_key_button = QPushButton("Paste key")
        paste_key_button.setToolTip("Import a public key (-----BEGIN PGP PUBLIC KEY BLOCK-----) from the clipboard")
        paste_key_button.clicked.connect(self.import_key_clipboard)
        key_row = QHBoxLayout()
        key_row.addWidget(import_file_button)
        key_row.addWidget(paste_key_button)
        key_row.addStretch(1)

        grid = QGridLayout()
        grid.addWidget(QLabel("File:"), 0, 0)
        grid.addLayout(path_row, 0, 1)
        grid.addWidget(QLabel("Signature:"), 1, 0)
        grid.addLayout(signature_row, 1, 1)
        grid.addWidget(QLabel("Fingerprint:"), 2, 0)
        grid.addWidget(self.fingerprint_field, 2, 1)
        grid.addWidget(self.hint, 3, 1)
        grid.addWidget(QLabel("Keys:"), 4, 0)
        grid.addLayout(key_row, 4, 1)

        self.verify_button = QPushButton("Verify signature")
        self.verify_button.setMinimumHeight(36)
        self.verify_button.clicked.connect(self.verify)
        self.busy = QProgressBar()
        self.busy.setRange(0, 0)
        self.busy.setVisible(False)

        self.result_icon = ResultIcon()
        self.result_text = QLabel("")
        self.result_text.setFont(result_font())
        self.result_text.setWordWrap(True)
        result_row = QHBoxLayout()
        result_row.addWidget(self.result_icon)
        result_row.addWidget(self.result_text, 1)

        self.details = QLabel("")
        self.details.setFont(mono)
        self.details.setWordWrap(True)
        self.details.setTextInteractionFlags(Qt.TextSelectableByMouse)

        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(12)
        content_layout.addWidget(self.drop_zone)
        content_layout.addLayout(grid)
        content_layout.addWidget(self.verify_button)
        content_layout.addWidget(self.busy)
        content_layout.addLayout(result_row)
        content_layout.addWidget(self.details)

        self.gpg_label = QLabel("")
        self.gpg_label.setStyleSheet("color: #80868b;")

        main = QVBoxLayout(self)
        main.setContentsMargins(18, 18, 18, 18)
        main.setSpacing(12)
        main.addWidget(self.banner)
        main.addWidget(self.content)
        main.addStretch(1)
        main.addWidget(self.gpg_label)

        self.detect_gpg()

    def detect_gpg(self):
        self.gpg, version = find_gpg()
        available = self.gpg is not None
        self.banner.setVisible(not available)
        self.content.setEnabled(available)
        self.gpg_label.setText(f"Using {version} ({self.gpg})" if available else "")

    def choose_file(self):
        start = os.path.dirname(self.path_field.text()) or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(self, "Choose file", start)
        if path:
            self.set_file(path)

    def choose_signature(self):
        start = os.path.dirname(self.path_field.text()) or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose signature", start, "Signatures (*.asc *.sig *.gpg);;All files (*)"
        )
        if path:
            self.signature_field.setText(path)

    def set_file(self, path: str):
        root, ext = os.path.splitext(path)
        if ext.lower() in SIGNATURE_EXTENSIONS and os.path.isfile(root):
            self.signature_field.setText(path)
            path = root
        else:
            for candidate in (path + e for e in SIGNATURE_EXTENSIONS):
                if os.path.isfile(candidate):
                    self.signature_field.setText(candidate)
                    break
        self.path_field.setText(path)
        self.drop_zone.show_file(path)

    def input_changed(self, *_):
        self.result_icon.set_state(None)
        self.result_text.setText("")
        self.details.setText("")
        self.update_hint()

    def update_hint(self):
        fpr = normalize_fingerprint(self.fingerprint_field.text())
        if not fpr:
            set_hint(self.hint, "")
        elif any(c not in string.hexdigits for c in fpr):
            set_hint(self.hint, "⚠ The fingerprint contains invalid characters (allowed: 0–9, A–F).")
        elif len(fpr) in (8, 16):
            set_hint(self.hint, "⚠ That is a short key ID. Use the full fingerprint (40 characters).")
        elif len(fpr) not in (40, 64):
            set_hint(self.hint, f"⚠ {len(fpr)} characters – a fingerprint has 40 (or 64).")
        else:
            set_hint(self.hint, "")

    def verify(self):
        if not self.gpg or (self.worker and self.worker.isRunning()):
            return
        path = os.path.expanduser(self.path_field.text().strip())
        signature = os.path.expanduser(self.signature_field.text().strip())
        if not os.path.isfile(path):
            self.show_result(False, "No valid file selected.")
            return
        if not os.path.isfile(signature):
            self.show_result(False, "No signature file selected.")
            return
        if self.hint.text():
            self.show_result(False, "Please fix the fingerprint first.")
            return

        self.verify_button.setEnabled(False)
        self.verify_button.setText("Verifying …")
        self.busy.setVisible(True)
        self.result_icon.set_state(None)
        self.result_text.setText("")
        self.details.setText("")

        command = [self.gpg, "--batch", "--no-tty", "--status-fd", "1", "--verify", signature, path]
        self.worker = GpgWorker(command)
        self.worker.done.connect(self.verification_done)
        self.worker.finished.connect(self.worker_finished)
        self.worker.start()

    def verification_done(self, returncode: int, stdout: str, stderr: str):
        expected = normalize_fingerprint(self.fingerprint_field.text())
        state, headline, details = interpret_verification(parse_status(stdout), stderr, expected)
        self.show_result(state, headline)
        self.details.setText(details)

    def worker_finished(self):
        self.verify_button.setEnabled(True)
        self.verify_button.setText("Verify signature")
        self.busy.setVisible(False)

    def import_key_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import public key", os.path.expanduser("~"),
            "OpenPGP keys (*.asc *.gpg *.pgp *.key);;All files (*)",
        )
        if path:
            self.import_key([self.gpg, "--batch", "--status-fd", "1", "--import", path])

    def import_key_clipboard(self):
        text = QApplication.clipboard().text()
        if "BEGIN PGP PUBLIC KEY BLOCK" not in text:
            QMessageBox.information(
                self, "Paste key",
                "The clipboard does not contain a public key.\n\n"
                "Copy the whole block from -----BEGIN PGP PUBLIC KEY BLOCK----- "
                "to -----END PGP PUBLIC KEY BLOCK----- and try again.",
            )
            return
        self.import_key([self.gpg, "--batch", "--status-fd", "1", "--import"], text.encode())

    def import_key(self, command: list, stdin: bytes = b""):
        try:
            result = subprocess.run(command, input=stdin, capture_output=True, timeout=60, env=subprocess_env())
        except (OSError, subprocess.SubprocessError) as e:
            QMessageBox.warning(self, "Import key", f"Could not run gpg: {e}")
            return
        status = parse_status(result.stdout.decode("utf-8", "replace"))
        fingerprints = [parts[1] for parts in status.get("IMPORT_OK", []) if len(parts) > 1]
        if not fingerprints:
            error = result.stderr.decode("utf-8", "replace").strip().splitlines()
            QMessageBox.warning(
                self, "Import key",
                "No key was imported.\n\n" + (error[-1].removeprefix("gpg: ") if error else ""),
            )
            return
        names = [unquote(" ".join(parts[1:])) for parts in status.get("IMPORTED", [])]
        lines = []
        for i, fpr in enumerate(fingerprints):
            name = names[i] if i < len(names) else "(already in your keyring)"
            lines.append(f"{name}\n{format_fingerprint(fpr.upper())}")
        QMessageBox.information(
            self, "Import key",
            "Imported:\n\n" + "\n\n".join(lines) +
            "\n\nCompare this fingerprint with the one on the publisher's website.",
        )
        self.input_changed()

    def show_result(self, state, text: str):
        self.result_icon.set_state(state)
        self.result_text.setStyleSheet(f"color: {state_color(state).name()};")
        self.result_text.setText(text)

    def stop(self):
        if self.worker and self.worker.isRunning():
            self.worker.wait()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setMinimumWidth(640)

        self.checksum_tab = ChecksumTab()
        self.signature_tab = SignatureTab()
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.addTab(self.checksum_tab, "Checksum")
        self.tabs.addTab(self.signature_tab, "Signature (GPG)")
        self.setCentralWidget(self.tabs)

    def open_file(self, path: str):
        self.checksum_tab.set_file(path)
        self.signature_tab.set_file(path)
        if os.path.splitext(path)[1].lower() in SIGNATURE_EXTENSIONS:
            self.tabs.setCurrentWidget(self.signature_tab)

    def closeEvent(self, event):
        self.checksum_tab.stop()
        self.signature_tab.stop()
        super().closeEvent(event)


def main():
    parser = argparse.ArgumentParser(
        description="Verify file checksums (MD5, SHA-1, SHA-256) and GPG signatures."
    )
    parser.add_argument("file", nargs="?", help="file (or signature) to check")
    args, qt_args = parser.parse_known_args()

    app = QApplication([sys.argv[0], *qt_args])
    app.setApplicationName(APP_NAME)
    icon_path = resource_path("icon.png")
    if os.path.isfile(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    window = MainWindow()
    if args.file and os.path.isfile(args.file):
        window.open_file(os.path.abspath(args.file))
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
