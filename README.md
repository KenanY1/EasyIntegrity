# Prüfsummen-Checker

Kleines GUI-Programm zum Prüfen von Datei-Prüfsummen mit **MD5**, **SHA-1** oder **SHA-256**.
Läuft unter **Linux** und **macOS**.

Bei korrekter Prüfsumme erscheint ein grüner Haken, bei falscher ein rotes Kreuz.

## Voraussetzungen

- Python 3.8 oder neuer
- [PySide6](https://pypi.org/project/PySide6/) (Qt für Python)

## Installation

**Linux (Arch / CachyOS):**

```bash
sudo pacman -S pyside6
```

**Linux (andere Distributionen) und macOS:**

```bash
pip install PySide6
```

Wenn pip auf deinem System „externally managed“ meldet, installierst du PySide6 am besten in einer virtuellen Umgebung:

```bash
python3 -m venv venv
source venv/bin/activate
pip install PySide6
```

## Starten

```bash
python3 pruefsummen_checker.py
```

Du kannst auch gleich eine Datei mitgeben:

```bash
python3 pruefsummen_checker.py /pfad/zur/datei.iso
```

Oder du machst das Skript ausführbar:

```bash
chmod +x pruefsummen_checker.py
./pruefsummen_checker.py
```

## Bedienung

1. **Datei wählen.** Dafür gibt es drei Wege: Du ziehst die Datei in das gestrichelte Feld, klickst auf das Feld oder auf „Durchsuchen …“, oder tippst den Pfad ein.
2. **Verfahren wählen:** MD5, SHA-1 oder SHA-256.
3. **Erwartete Prüfsumme einfügen** (z. B. von der Download-Seite).
4. **Prüfen** klicken oder Enter drücken.

Das Ergebnis:

- ✅ grüner Haken: Die Prüfsumme stimmt.
- ❌ rotes Kreuz: Die Prüfsumme stimmt nicht, oder die Datei konnte nicht gelesen werden.

Unter „Berechnet“ steht die tatsächliche Prüfsumme der Datei. Mit „Kopieren“ landet sie in der Zwischenablage.
Lässt du das Feld „Erwartet“ leer, berechnet das Programm nur die Prüfsumme.

## Akzeptierte Eingabeformate

Groß- und Kleinschreibung spielt keine Rolle. Du kannst die Ausgabe gängiger Tools direkt einfügen:

| Format | Beispiel |
|---|---|
| Nur die Prüfsumme | `e3b0c44298fc1c14...` |
| `sha256sum` / `md5sum` / `shasum` | `e3b0c44298fc1c14...  datei.iso` |
| `md5` / `shasum` im BSD-Stil (macOS) | `MD5 (datei.iso) = d41d8cd98f00b204...` |

## Hinweise

- Passt die Länge der eingegebenen Prüfsumme nicht zum gewählten Verfahren, zeigt das Programm einen Hinweis an, z. B. „64 Zeichen – MD5 hat 32. Die Länge passt zu SHA-256.“

  | Verfahren | Länge (Hex-Zeichen) |
  |---|---|
  | MD5 | 32 |
  | SHA-1 | 40 |
  | SHA-256 | 64 |

- Große Dateien (z. B. ISO-Images) werden im Hintergrund in 1-MiB-Blöcken eingelesen. Dabei läuft ein Fortschrittsbalken mit, und das Fenster friert nicht ein.
- Der grüne Haken und das rote Kreuz werden selbst gezeichnet. Sie werden deshalb immer angezeigt, auch wenn bestimmte Schriftarten fehlen.
- **MD5 und SHA-1 gelten als kryptografisch gebrochen.** Gegen zufällige Übertragungsfehler schützen sie weiterhin, gegen gezielte Manipulation aber nicht. Wenn möglich, nimm SHA-256.
