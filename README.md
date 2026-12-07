# EasyChecksum

🇬🇧 English | [🇩🇪 Deutsch](README.de.md)

EasyChecksum is a small desktop app that checks whether a downloaded file is intact.
It compares the file's checksum with the one published on the download page. **MD5**, **SHA-1** and **SHA-256** are supported.

✅ Green check mark: the file is fine. ❌ Red cross: the checksum does not match.

![Screenshot](screenshot.png)

**Features**

- Drag & drop files into the window or pick them with a file dialog
- Choose between MD5, SHA-1 and SHA-256
- Also accepts the output of `sha256sum`, `shasum` and `md5` as input
- Large files such as ISO images are hashed in the background, with a progress bar
- Runs on **Linux** and **macOS**
- Interface in **English** and **German**, chosen automatically from your system language

---

## Contents

1. [Quick start](#quick-start)
2. [Usage](#usage)
3. [Building your own app](#building-your-own-app)
4. [Troubleshooting](#troubleshooting)

---

## Quick start

This runs the program straight from the source code. It takes about two minutes.

### Requirements

- **Python 3.10 or newer** (check with `python3 --version`)
- **Git**

> **macOS:** The `python3` that ships with macOS is usually only version 3.9. The app still runs with it, but you get an older version of PySide6.
> It's better to install Python from [python.org](https://www.python.org/downloads/macos/). It's a regular installer, so you don't need Homebrew.

### Install and run

```bash
git clone https://github.com/KenanY1/Pruefsummen-checker.git
cd Pruefsummen-checker
python3 -m venv venv
source venv/bin/activate
python -m pip install PySide6
python easychecksum.py
```

In order, these commands download the repository, create and activate a virtual environment (`venv`), install the GUI library [PySide6](https://pypi.org/project/PySide6/) and start the app.

### Running it again later

You have to activate the virtual environment again in every new terminal:

```bash
cd Pruefsummen-checker
source venv/bin/activate
python easychecksum.py
```

You can also pass a file directly:

```bash
python easychecksum.py ~/Downloads/file.iso
```

The interface uses your system language (German or English). To force a language, use `--lang`:

```bash
python easychecksum.py --lang en
```

> **Arch Linux / CachyOS:** Instead of using a venv, you can install PySide6 with pacman: `sudo pacman -S pyside6`.
> Then start the app without a venv using `python3 easychecksum.py`.

---

## Usage

1. **Choose a file.** Drag it into the dashed area, click the area or **Browse …**, or type the path.
2. **Choose the algorithm:** MD5, SHA-1 or SHA-256. Use the one named on the download page.
3. **Paste the expected checksum** into the **Expected** field, for example from the download page.
4. Click **Check** or press Enter.

| Result | Meaning |
|---|---|
| ✅ green check mark | The checksum matches. The file is complete and unmodified. |
| ❌ red cross | The checksum does not match, or the file could not be read. Download the file again. |

The **Calculated** field shows the file's actual checksum, and **Copy** copies it to the clipboard.
If you leave **Expected** empty, the app only calculates the checksum.

### Accepted input formats

Upper and lower case don't matter. You can paste the output of common tools directly:

| Format | Example |
|---|---|
| Checksum only | `e3b0c44298fc1c14...` |
| `sha256sum` / `md5sum` / `shasum` | `e3b0c44298fc1c14...  file.iso` |
| `md5` / `shasum` in BSD style (macOS) | `MD5 (file.iso) = d41d8cd98f00b204...` |

### Which algorithm is it?

You can tell from the length of the checksum. If the length doesn't match the selected algorithm, the app shows a hint.

| Algorithm | Length (hex characters) |
|---|---|
| MD5 | 32 |
| SHA-1 | 40 |
| SHA-256 | 64 |

> **A note on security:** MD5 and SHA-1 are cryptographically broken. They still catch accidental transfer errors, but not deliberate tampering. Use SHA-256 whenever you can.
> A checksum only shows that the file matches the published checksum. Whether the file really comes from the publisher is something you check with a **GPG signature**, if the project provides one.

---

## Building your own app

[PyInstaller](https://pyinstaller.org/) turns the script into a standalone app that runs without Python or a venv.

**Important:** You have to build on each system yourself. Build the macOS app on a Mac and the Linux version on Linux.

### Preparation (macOS and Linux)

```bash
cd Pruefsummen-checker
python3 -m venv venv
source venv/bin/activate
python -m pip install PySide6 pyinstaller
```

> Always run PyInstaller as **`python -m PyInstaller`** (capital P and I), not just `pyinstaller`.
> That way it is guaranteed to use the Python from the venv. Otherwise PySide6 is missing from the finished app, and the app crashes on startup.

### macOS: `.app` and `.dmg`

**1. Build the app**

```bash
python -m PyInstaller --noconfirm --clean --windowed \
  --name Pruefsummen-Checker \
  --osx-bundle-identifier de.pruefsummen-checker \
  easychecksum.py
```

The result is `dist/Pruefsummen-Checker.app`.

**2. Test it**

```bash
./dist/Pruefsummen-Checker.app/Contents/MacOS/Pruefsummen-Checker
```

If the window opens, the app works. Any error messages appear here in the terminal.

**3. Install it**

```bash
cp -R dist/Pruefsummen-Checker.app /Applications/
```

**4. Optional: create a `.dmg` for sharing**

```bash
mkdir dmg
cp -R dist/Pruefsummen-Checker.app dmg/
ln -s /Applications dmg/Applications
hdiutil create -volname "Pruefsummen-Checker" -srcfolder dmg -ov -format UDZO Pruefsummen-Checker.dmg
```

Double-click the `.dmg` and drag the app onto „Applications“.

<details>
<summary><b>Optional: custom app icon (macOS)</b></summary>

Put an `icon.png` of 1024×1024 pixels into the folder and turn it into an `.icns` file. The tools `sips` and `iconutil` come with macOS:

```bash
mkdir icon.iconset
for s in 16 32 128 256 512; do
  sips -z $s $s icon.png --out icon.iconset/icon_${s}x${s}.png
  sips -z $((s*2)) $((s*2)) icon.png --out icon.iconset/icon_${s}x${s}@2x.png
done
iconutil -c icns icon.iconset
```

Then add `--icon icon.icns` to the build command in step 1.
</details>

> **Gatekeeper:** The app is not signed by Apple. It starts normally on the Mac you built it on.
> On any other Mac, macOS blocks it on first launch. You can allow it under **System Settings → Privacy & Security → "Open Anyway"**
> or with `xattr -dr com.apple.quarantine /Applications/Pruefsummen-Checker.app`.

### Linux: executable with a menu entry

**1. Build the app**

```bash
python -m PyInstaller --noconfirm --clean --windowed --onefile \
  --name Pruefsummen-Checker \
  easychecksum.py
```

The result is a single file: `dist/Pruefsummen-Checker`.

**2. Test it**

```bash
./dist/Pruefsummen-Checker
```

**3. Install it for your user** (no sudo needed)

```bash
mkdir -p ~/.local/bin ~/.local/share/applications
cp dist/Pruefsummen-Checker ~/.local/bin/pruefsummen-checker

cat > ~/.local/share/applications/pruefsummen-checker.desktop <<EOF
[Desktop Entry]
Type=Application
Name=EasyChecksum
Comment=Verify file checksums (MD5, SHA-1, SHA-256)
Exec=$HOME/.local/bin/pruefsummen-checker %f
Icon=security-high
Terminal=false
Categories=Utility;
EOF
```

The app now shows up in your application menu. In the terminal you start it with `pruefsummen-checker`, as long as `~/.local/bin` is in your `PATH`.

**Uninstall:**

```bash
rm ~/.local/bin/pruefsummen-checker ~/.local/share/applications/pruefsummen-checker.desktop
```

> **Sharing with other Linux systems:** The built file only runs on systems whose glibc is at least as new as the one on the build machine.
> A build on Arch or CachyOS therefore often won't run on older distributions such as Ubuntu LTS. In that case, build on the oldest system you want to support.

### Cleaning up after building

```bash
deactivate
rm -rf build dist dmg icon.iconset *.spec
```

---

## Troubleshooting

**`ModuleNotFoundError: No module named 'PySide6'` when running from source**
The venv is not active. Activate it with `source venv/bin/activate` and start the app again.

**`ModuleNotFoundError: No module named 'PySide6'` in the built app**
PyInstaller used a Python without PySide6. Rebuild with the venv active, using `python -m PyInstaller … --clean` instead of `pyinstaller`.

**`pip: command not found` (macOS)**
Use `python3 -m pip` instead of `pip`.

**`Could not load the Qt platform plugin "xcb"` (Linux)**
A system library is missing. Install it and start the app again (rebuild the app if you already built it):

| Distribution | Command |
|---|---|
| Arch / CachyOS | `sudo pacman -S xcb-util-cursor` |
| Debian / Ubuntu | `sudo apt install libxcb-cursor0` |
| Fedora | `sudo dnf install xcb-util-cursor` |

**`Killed: 9` when starting the app (macOS)**
The app's signature is invalid, usually because the app was modified after it was built. Re-sign it:

```bash
codesign --force --deep --sign - dist/Pruefsummen-Checker.app
```

**"App is damaged" or "cannot be opened" (macOS)**
That's Gatekeeper. See the note in the [macOS](#macos-app-and-dmg) section.
