# Prüfsummen-Checker

[🇬🇧 English](README.md) | 🇩🇪 Deutsch

Ein kleines Programm mit grafischer Oberfläche, das prüft, ob eine heruntergeladene Datei unverändert ist.
Es vergleicht die Prüfsumme der Datei mit der Prüfsumme von der Download-Seite. Unterstützt werden **MD5**, **SHA-1** und **SHA-256**.

✅ Grüner Haken: Die Datei ist in Ordnung. ❌ Rotes Kreuz: Die Prüfsumme stimmt nicht.

![Screenshot](screenshot-de.png)

**Funktionen**

- Dateien per Drag & Drop hineinziehen oder über einen Dialog auswählen
- MD5, SHA-1 und SHA-256 zur Auswahl
- Versteht auch die Ausgabe von `sha256sum`, `shasum` und `md5`
- Große Dateien wie ISO-Images werden im Hintergrund mit Fortschrittsbalken berechnet
- Läuft unter **Linux** und **macOS**
- Oberfläche auf **Deutsch** und **Englisch**, je nach Systemsprache

---

## Inhalt

1. [Schnellstart](#schnellstart)
2. [Bedienung](#bedienung)
3. [Eigene App bauen](#eigene-app-bauen)
4. [Fehlerbehebung](#fehlerbehebung)

---

## Schnellstart

So startest du das Programm direkt aus dem Quellcode. Das dauert etwa zwei Minuten.

### Voraussetzungen

- **Python 3.10 oder neuer** (prüfen mit `python3 --version`)
- **Git**

> **macOS:** Das vorinstallierte `python3` von Apple ist meist nur Version 3.9. Damit läuft das Programm zwar, du bekommst aber nur eine ältere PySide6-Version.
> Besser installierst du Python von [python.org](https://www.python.org/downloads/macos/). Das ist ein normaler Installer, Homebrew brauchst du nicht.

### Installieren und starten

```bash
git clone https://github.com/KenanY1/Pruefsummen-checker.git
cd Pruefsummen-checker
python3 -m venv venv
source venv/bin/activate
python -m pip install PySide6
python easychecksum.py
```

Die Befehle machen der Reihe nach Folgendes: Repo herunterladen, eine virtuelle Umgebung (`venv`) anlegen und aktivieren, die GUI-Bibliothek [PySide6](https://pypi.org/project/PySide6/) installieren und das Programm starten.

### Später erneut starten

Die virtuelle Umgebung musst du in jedem neuen Terminal wieder aktivieren:

```bash
cd Pruefsummen-checker
source venv/bin/activate
python easychecksum.py
```

Du kannst auch gleich eine Datei mitgeben:

```bash
python easychecksum.py ~/Downloads/datei.iso
```

Die Oberfläche richtet sich nach der Systemsprache (Deutsch oder Englisch). Mit `--lang` legst du die Sprache selbst fest:

```bash
python easychecksum.py --lang de
```

> **Arch Linux / CachyOS:** Statt der venv kannst du PySide6 auch über pacman installieren: `sudo pacman -S pyside6`.
> Dann startest du ohne venv einfach mit `python3 easychecksum.py`.

---

## Bedienung

1. **Datei wählen.** Zieh die Datei in das gestrichelte Feld, klick auf das Feld oder auf „Durchsuchen …“, oder tipp den Pfad ein.
2. **Verfahren wählen:** MD5, SHA-1 oder SHA-256. Nimm das Verfahren, das auf der Download-Seite angegeben ist.
3. **Erwartete Prüfsumme einfügen,** zum Beispiel von der Download-Seite.
4. **Prüfen** klicken oder Enter drücken.

| Ergebnis | Bedeutung |
|---|---|
| ✅ grüner Haken | Die Prüfsumme stimmt. Die Datei ist vollständig und unverändert. |
| ❌ rotes Kreuz | Die Prüfsumme stimmt nicht, oder die Datei konnte nicht gelesen werden. Lade die Datei am besten neu herunter. |

Unter **„Berechnet“** steht die tatsächliche Prüfsumme der Datei. Mit **„Kopieren“** landet sie in der Zwischenablage.
Lässt du das Feld „Erwartet“ leer, berechnet das Programm nur die Prüfsumme.

### Akzeptierte Eingabeformate

Groß- und Kleinschreibung spielt keine Rolle. Du kannst auch die Ausgabe gängiger Tools direkt einfügen:

| Format | Beispiel |
|---|---|
| Nur die Prüfsumme | `e3b0c44298fc1c14...` |
| `sha256sum` / `md5sum` / `shasum` | `e3b0c44298fc1c14...  datei.iso` |
| `md5` / `shasum` im BSD-Stil (macOS) | `MD5 (datei.iso) = d41d8cd98f00b204...` |

### Welches Verfahren passt?

Das erkennst du an der Länge der Prüfsumme. Passt die Länge nicht zum gewählten Verfahren, zeigt das Programm einen Hinweis an.

| Verfahren | Länge (Hex-Zeichen) |
|---|---|
| MD5 | 32 |
| SHA-1 | 40 |
| SHA-256 | 64 |

> **Hinweis zur Sicherheit:** MD5 und SHA-1 gelten als kryptografisch gebrochen. Gegen zufällige Übertragungsfehler schützen sie weiterhin, gegen gezielte Manipulation aber nicht. Nimm wenn möglich SHA-256.
> Eine Prüfsumme zeigt nur, dass die Datei zur angegebenen Prüfsumme passt. Ob die Datei wirklich vom Herausgeber stammt, prüfst du mit einer **GPG-Signatur**, falls das Projekt eine anbietet.

---

## Eigene App bauen

Mit [PyInstaller](https://pyinstaller.org/) machst du aus dem Skript eine eigenständige App. Sie läuft danach ohne installiertes Python und ohne venv.

**Wichtig:** Du musst auf jedem System selbst bauen. Die macOS-App baust du auf einem Mac, die Linux-Version unter Linux.

### Vorbereitung (macOS und Linux)

```bash
cd Pruefsummen-checker
python3 -m venv venv
source venv/bin/activate
python -m pip install PySide6 pyinstaller
```

> Rufe PyInstaller immer über **`python -m PyInstaller`** auf (großes P und I) und nicht nur über `pyinstaller`.
> So wird sicher das Python aus der venv verwendet. Sonst fehlt PySide6 in der fertigen App, und sie stürzt beim Start ab.

### macOS: `.app` und `.dmg`

**1. Die App bauen**

```bash
python -m PyInstaller --noconfirm --clean --windowed \
  --name Pruefsummen-Checker \
  --osx-bundle-identifier de.pruefsummen-checker \
  easychecksum.py
```

Das Ergebnis ist `dist/Pruefsummen-Checker.app`.

**2. Testen**

```bash
./dist/Pruefsummen-Checker.app/Contents/MacOS/Pruefsummen-Checker
```

Wenn sich das Fenster öffnet, funktioniert die App. Fehlermeldungen erscheinen hier im Terminal.

**3. Installieren**

```bash
cp -R dist/Pruefsummen-Checker.app /Applications/
```

**4. Optional: eine `.dmg` zum Weitergeben erstellen**

```bash
mkdir dmg
cp -R dist/Pruefsummen-Checker.app dmg/
ln -s /Applications dmg/Programme
hdiutil create -volname "Prüfsummen-Checker" -srcfolder dmg -ov -format UDZO Pruefsummen-Checker.dmg
```

Die `.dmg` öffnest du per Doppelklick und ziehst die App auf „Programme“.

<details>
<summary><b>Optional: eigenes App-Icon (macOS)</b></summary>

Leg ein `icon.png` mit 1024×1024 Pixeln in den Ordner und erzeuge daraus eine `.icns`. Die Werkzeuge `sips` und `iconutil` sind auf dem Mac schon vorhanden:

```bash
mkdir icon.iconset
for s in 16 32 128 256 512; do
  sips -z $s $s icon.png --out icon.iconset/icon_${s}x${s}.png
  sips -z $((s*2)) $((s*2)) icon.png --out icon.iconset/icon_${s}x${s}@2x.png
done
iconutil -c icns icon.iconset
```

Dann gibst du beim Bauen in Schritt 1 zusätzlich `--icon icon.icns` an.
</details>

> **Gatekeeper:** Die App ist nicht bei Apple signiert. Auf dem Mac, auf dem du sie gebaut hast, startet sie normal.
> Auf einem anderen Mac blockiert macOS sie beim ersten Start. Freigeben kannst du sie unter **Systemeinstellungen → Datenschutz & Sicherheit → „Dennoch öffnen“**
> oder mit `xattr -dr com.apple.quarantine /Applications/Pruefsummen-Checker.app`.

### Linux: ausführbare Datei mit Menüeintrag

**1. Die App bauen**

```bash
python -m PyInstaller --noconfirm --clean --windowed --onefile \
  --name Pruefsummen-Checker \
  easychecksum.py
```

Das Ergebnis ist eine einzelne Datei: `dist/Pruefsummen-Checker`.

**2. Testen**

```bash
./dist/Pruefsummen-Checker
```

**3. Für deinen Benutzer installieren** (ohne sudo)

```bash
mkdir -p ~/.local/bin ~/.local/share/applications
cp dist/Pruefsummen-Checker ~/.local/bin/pruefsummen-checker

cat > ~/.local/share/applications/pruefsummen-checker.desktop <<EOF
[Desktop Entry]
Type=Application
Name=Prüfsummen-Checker
Comment=Prüfsummen von Dateien prüfen (MD5, SHA-1, SHA-256)
Exec=$HOME/.local/bin/pruefsummen-checker %f
Icon=security-high
Terminal=false
Categories=Utility;
EOF
```

Danach findest du den Prüfsummen-Checker im Anwendungsmenü. Im Terminal startest du ihn mit `pruefsummen-checker`, sofern `~/.local/bin` in deinem `PATH` liegt.

**Deinstallieren:**

```bash
rm ~/.local/bin/pruefsummen-checker ~/.local/share/applications/pruefsummen-checker.desktop
```

> **Weitergeben an andere Linux-Systeme:** Die gebaute Datei läuft nur auf Systemen, deren glibc mindestens so neu ist wie die des Build-Rechners.
> Ein Build auf Arch oder CachyOS läuft deshalb oft nicht auf älteren Distributionen wie Ubuntu LTS. Baue in dem Fall auf dem ältesten System, das du unterstützen willst.

### Aufräumen nach dem Bauen

```bash
deactivate
rm -rf build dist dmg icon.iconset *.spec
```

---

## Fehlerbehebung

**`ModuleNotFoundError: No module named 'PySide6'` beim Start aus dem Quellcode**
Die venv ist nicht aktiv. Aktiviere sie mit `source venv/bin/activate` und starte das Programm neu.

**`ModuleNotFoundError: No module named 'PySide6'` in der gebauten App**
PyInstaller hat ein Python ohne PySide6 verwendet. Baue in der aktiven venv neu, mit `python -m PyInstaller … --clean` statt `pyinstaller`.

**`pip: command not found` (macOS)**
Verwende `python3 -m pip` statt `pip`.

**`Could not load the Qt platform plugin "xcb"` (Linux)**
Eine Systembibliothek fehlt. Installiere sie und starte das Programm neu (eine schon gebaute App baust du danach neu):

| Distribution | Befehl |
|---|---|
| Arch / CachyOS | `sudo pacman -S xcb-util-cursor` |
| Debian / Ubuntu | `sudo apt install libxcb-cursor0` |
| Fedora | `sudo dnf install xcb-util-cursor` |

**`Killed: 9` beim Start der App (macOS)**
Die Signatur der App ist ungültig, meist weil die App nach dem Bauen verändert wurde. Signiere sie neu:

```bash
codesign --force --deep --sign - dist/Pruefsummen-Checker.app
```

**„App ist beschädigt“ oder „kann nicht geöffnet werden“ (macOS)**
Das ist Gatekeeper, siehe den Hinweis im Abschnitt [macOS](#macos-app-und-dmg).
