# EasyIntegrity

EasyIntegrity is a small desktop app that checks whether a downloaded file is intact and authentic.
It compares the file's checksum with the one published on the download page (**MD5**, **SHA-1**, **SHA-256**)
and verifies **GPG signatures**, so you can also confirm who published the file.

✅ Green check mark: the file is fine. ❌ Red cross: something is wrong.

![Checksum tab](screenshot.png)

![Signature tab](screenshot-signature.png)

**Features**

- Drag & drop files into the window or pick them with a file dialog
- Choose between MD5, SHA-1 and SHA-256
- Also accepts the output of `sha256sum`, `shasum` and `md5` as input
- Large files such as ISO images are hashed in the background, with a progress bar
- Verifies GPG signatures (`.asc` / `.sig`) and compares the signing key's fingerprint
- Imports public keys from a file or straight from the clipboard
- Runs on **Linux** and **macOS**

---

## Contents

1. [Releases](#releases)
2. [Quick start (from source)](#quick-start-from-source)
3. [Usage: checksums](#usage-checksums)
4. [Usage: GPG signatures](#usage-gpg-signatures)
5. [Building your own app](#building-your-own-app)
6. [Troubleshooting](#troubleshooting)

---

## Releases

Ready-to-use versions are available on the **[Releases page](https://github.com/KenanY1/EasyIntegrity/releases/latest)**.
You don't need Python, just download and start. Only the signature tab needs [GnuPG](#installing-gnupg) to be installed.

| System | File |
|---|---|
| macOS with Apple Silicon (M1, M2, M3 …) | `EasyIntegrity-macos-arm64.dmg` |
| macOS with Intel processor | `EasyIntegrity-macos-x86_64.dmg` |
| Linux (x86_64) | `EasyIntegrity-linux-x86_64.AppImage` |

Each file comes with a `.sha256` file containing its checksum.

### macOS

Not sure which Mac you have? Click the Apple menu → **About This Mac**. If it says **Chip: Apple M…**, take `arm64`.
If it says **Processor: … Intel …**, take `x86_64`.

1. Download the matching `.dmg` and open it with a double-click.
2. Drag **EasyIntegrity** onto **Applications**.
3. Start EasyIntegrity from your Applications folder.

The app is not signed by Apple, so macOS blocks it the first time you start it.
Open **System Settings → Privacy & Security**, scroll down and click **"Open Anyway"**. After that, it starts normally.

Alternatively, remove the block in the terminal:

```bash
xattr -dr com.apple.quarantine /Applications/EasyIntegrity.app
```

### Linux

1. Download `EasyIntegrity-linux-x86_64.AppImage`.
2. Make it executable and start it:

```bash
chmod +x EasyIntegrity-linux-x86_64.AppImage
./EasyIntegrity-linux-x86_64.AppImage
```

In most file managers you can also right-click the file → **Properties → Permissions → "Allow executing file as program"** and then start it with a double-click.

The AppImage runs on most current distributions (Ubuntu 22.04 and newer, Debian 12, Fedora, Arch, openSUSE …) and needs no installation.
If it doesn't start because FUSE is missing, run it with `./EasyIntegrity-linux-x86_64.AppImage --appimage-extract-and-run`.

### Verifying your download

Compare the checksum of the downloaded file with the one in the matching `.sha256` file:

```bash
shasum -a 256 EasyIntegrity-macos-arm64.dmg        # macOS (Apple Silicon)
shasum -a 256 EasyIntegrity-macos-x86_64.dmg       # macOS (Intel)
sha256sum EasyIntegrity-linux-x86_64.AppImage      # Linux
```

Once EasyIntegrity is installed, you can of course use it to check future versions yourself.

> **ARM Linux (e.g. Raspberry Pi)?** There is no ready-made version for it yet. Run EasyIntegrity [from source](#quick-start-from-source)
> or [build it yourself](#building-your-own-app).

---

## Quick start (from source)

This runs the program straight from the source code. It takes about two minutes.

### Requirements

- **Python 3.10 or newer** (check with `python3 --version`)
- **Git**
- **GnuPG 2.x** *(optional)*, only needed for the signature tab. Without it, that tab is greyed out.

> **macOS:** The `python3` that ships with macOS is usually only version 3.9. The app still runs with it, but you get an older version of PySide6.
> It's better to install Python from [python.org](https://www.python.org/downloads/macos/). It's a regular installer, so you don't need Homebrew.

### Install and run

```bash
git clone https://github.com/KenanY1/EasyIntegrity.git
cd EasyIntegrity
python3 -m venv venv
source venv/bin/activate
python -m pip install PySide6
python easyintegrity.py
```

In order, these commands download the repository, create and activate a virtual environment (`venv`), install the GUI library [PySide6](https://pypi.org/project/PySide6/) and start the app.

### Running it again later

You have to activate the virtual environment again in every new terminal:

```bash
cd EasyIntegrity
source venv/bin/activate
python easyintegrity.py
```

You can also pass a file directly:

```bash
python easyintegrity.py ~/Downloads/file.iso
```

> **Arch Linux / CachyOS:** Instead of using a venv, you can install PySide6 with pacman: `sudo pacman -S pyside6`.
> Then start the app without a venv using `python3 easyintegrity.py`.

---

## Usage: checksums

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

## Usage: GPG signatures

Many projects publish a signature file next to their download, for example `app.dmg` and `app.dmg.asc`.
The **Signature (GPG)** tab checks that the file was signed by the publisher's key and has not been changed since.

1. **Choose the file** in the dashed area. If a matching `.asc`, `.sig` or `.gpg` file lies in the same folder, it is picked up automatically.
   You can also drop the signature file itself; the app then finds the file it belongs to.
2. **Paste the fingerprint** of the publisher's key into **Fingerprint**. Take it from the publisher's **official website**. Spaces and upper/lower case don't matter.
3. Click **Verify signature**.

If the app says *Public key missing*, get the publisher's public key from their website and import it with **Import key file …**,
or copy the whole `-----BEGIN PGP PUBLIC KEY BLOCK-----` block and click **Paste key**. Then verify again.

| Result | Meaning |
|---|---|
| ✅ Signature valid – fingerprint matches | The file is unmodified and was signed with the key you expected. |
| ⚠️ Signature valid – compare the fingerprint | The signature is correct, but you didn't enter a fingerprint. Compare the one shown with the publisher's website. |
| ⚠️ Public key missing | The key that made the signature is not in your keyring yet. Import it and verify again. |
| ⚠️ Signature valid, but the key has expired | The signature itself is fine, but the key is past its expiry date. Check the publisher's website for a newer key. |
| ❌ Signature is BAD | The file was changed or doesn't belong to this signature. Don't use it. |
| ❌ Signature from a DIFFERENT key | The file is signed, but not with the key you expected. Don't use it. |
| ❌ The signing key has been REVOKED | The publisher has withdrawn this key. Don't trust the signature. |

> **Why the fingerprint matters:** Anyone can create a key and sign a file with it. A valid signature only proves something
> if the key really belongs to the publisher, and you confirm that by comparing the fingerprint with a trusted source.

### Installing GnuPG

The signature tab uses the `gpg` program installed on your computer. Without it, the tab is greyed out and shows how to install it.
After installing, click **Check again**.

| System | How to install |
|---|---|
| macOS | [GPG Suite](https://gpgtools.org) (regular installer) or `brew install gnupg` |
| Arch / CachyOS | `sudo pacman -S gnupg` (usually already installed) |
| Debian / Ubuntu | `sudo apt install gnupg` (usually already installed) |
| Fedora | `sudo dnf install gnupg2` (usually already installed) |

Install only one GnuPG on a Mac, not GPG Suite and Homebrew side by side. The app finds `gpg` in the usual places,
even when it is started from Finder. The keys you import are stored in your normal GnuPG keyring (`~/.gnupg`), so they are also available in the terminal.

---

## Building your own app

[PyInstaller](https://pyinstaller.org/) turns the script into a standalone app that runs without Python or a venv.

**Important:** You have to build on each system yourself. Build the macOS app on a Mac and the Linux version on Linux.

### Preparation (macOS and Linux)

```bash
cd EasyIntegrity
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
  --name EasyIntegrity \
  --icon icon.icns \
  --add-data "icon.png:." \
  --osx-bundle-identifier io.github.kenany1.easyintegrity \
  easyintegrity.py
```

The result is `dist/EasyIntegrity.app`, with the app icon from `icon.icns`.

By default, the app is built for the processor of the Mac you build on.
To build for the other type, add `--target-arch arm64` (Apple Silicon) or `--target-arch x86_64` (Intel) to the command.
This only works with the Python from [python.org](https://www.python.org/downloads/macos/), because it contains both architectures.
Build into separate folders (e.g. `--distpath dist-arm64`) so the two versions don't overwrite each other, and name the `.dmg` files `EasyIntegrity-macos-arm64.dmg` and `EasyIntegrity-macos-x86_64.dmg`.

**2. Test it**

```bash
./dist/EasyIntegrity.app/Contents/MacOS/EasyIntegrity
```

If the window opens, the app works. Any error messages appear here in the terminal.

**3. Install it**

```bash
cp -R dist/EasyIntegrity.app /Applications/
```

**4. Optional: create a `.dmg` for sharing**

```bash
mkdir dmg
cp -R dist/EasyIntegrity.app dmg/
ln -s /Applications dmg/Applications
hdiutil create -volname "EasyIntegrity" -srcfolder dmg -ov -format UDZO EasyIntegrity.dmg
```

Double-click the `.dmg` and drag the app onto „Applications“.

<details>
<summary><b>Changing the app icon (macOS)</b></summary>

The icon lives in two files: `icon.png` (1024×1024 pixels, used for the window and on Linux) and `icon.icns` (used for the macOS app).
If you replace `icon.png`, regenerate `icon.icns` from it. The tools `sips` and `iconutil` come with macOS:

```bash
mkdir icon.iconset
for s in 16 32 128 256 512; do
  sips -z $s $s icon.png --out icon.iconset/icon_${s}x${s}.png
  sips -z $((s*2)) $((s*2)) icon.png --out icon.iconset/icon_${s}x${s}@2x.png
done
iconutil -c icns icon.iconset
rm -rf icon.iconset
```

macOS caches app icons. If the old icon still shows after rebuilding, remove the app from `/Applications`, copy the new one in, and run `killall Dock`.
</details>

> **Gatekeeper:** The app is not signed by Apple. It starts normally on the Mac you built it on.
> On any other Mac, macOS blocks it on first launch. You can allow it under **System Settings → Privacy & Security → "Open Anyway"**
> or with `xattr -dr com.apple.quarantine /Applications/EasyIntegrity.app`.

### Linux: executable with a menu entry

**1. Build the app**

```bash
python -m PyInstaller --noconfirm --clean --windowed --onefile \
  --name EasyIntegrity \
  --add-data "icon.png:." \
  easyintegrity.py
```

The result is a single file: `dist/EasyIntegrity`.

**2. Test it**

```bash
./dist/EasyIntegrity
```

**3. Install it for your user** (no sudo needed)

```bash
mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/icons
cp dist/EasyIntegrity ~/.local/bin/easyintegrity
cp icon.png ~/.local/share/icons/easyintegrity.png

cat > ~/.local/share/applications/easyintegrity.desktop <<EOF
[Desktop Entry]
Type=Application
Name=EasyIntegrity
Comment=Verify file checksums (MD5, SHA-1, SHA-256)
Exec=$HOME/.local/bin/easyintegrity %f
Icon=$HOME/.local/share/icons/easyintegrity.png
Terminal=false
Categories=Utility;
EOF
```

The app now shows up in your application menu. In the terminal you start it with `easyintegrity`, as long as `~/.local/bin` is in your `PATH`.

**Uninstall:**

```bash
rm ~/.local/bin/easyintegrity ~/.local/share/applications/easyintegrity.desktop ~/.local/share/icons/easyintegrity.png
```

> **Sharing with other Linux systems:** The built file only runs on systems whose glibc is at least as new as the one on the build machine.
> A build on Arch or CachyOS therefore often won't run on older distributions such as Ubuntu LTS. In that case, build on the oldest system you want to support.

### Cleaning up after building

```bash
deactivate
rm -rf build dist dmg *.spec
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
codesign --force --deep --sign - dist/EasyIntegrity.app
```

**The signature tab is greyed out**
GnuPG was not found. Install it (see [Installing GnuPG](#installing-gnupg)) and click **Check again**. In the terminal, `gpg --version` should print `gpg (GnuPG) 2.x`.

**"Public key missing" although I imported the key**
The signature may have been made with a different key, or the key file contained another key. Compare the key ID in the message with the fingerprint on the publisher's website.

**"App is damaged" or "cannot be opened" (macOS)**
That's Gatekeeper. See the note in the [macOS](#macos-app-and-dmg) section.
