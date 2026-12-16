# Linux packaging and verification

The x86-64 packages share one launcher, frontend and assessment backend. The builder pins the Python executable, AppImage runtime and Python wheels. Build in a clean Linux x86-64 environment with Python 3.12, pip, uv, dpkg-deb, desktop-file-utils, curl and squashfs-tools with zstd support. Run in the repository root.

```bash
mkdir -p dist/linux-input
uv python install 3.12.16 --install-dir "$PWD/dist/linux-input" --no-bin
export VF_PYTHON="$PWD/dist/linux-input/cpython-3.12.16-linux-x86_64-gnu"
export VF_RUNTIME="$PWD/dist/linux-input/runtime-x86_64"
curl -fL https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 -o "$VF_RUNTIME"
python3.12 linux/build.py
python3.12 linux/check.py
```

The reference interpreter is the python-build-standalone 20261211 build. The type 2 runtime corresponds to AppImage/type2-runtime commit fedfad51acc2860b2916a1eef32ba4a500ff31ef. The continuous release may move. If hashes change, obtain the matching archived versions or review the new inputs before updating the pins. Retain the runtime license. The package metadata uses packaging@vaptforge.invalid as a placeholder until the maintainer provides a public contact email.

The builder creates downloads/linux and regenerates install.sh with the actual .deb hash. Keep both generated scripts beside their matching package. The package reader uses Python isolated mode. The terminal launcher only listens on loopback. The Linux scripts do not modify system Python or shell startup files.

## Checks

Run linux/check.py as an ordinary user with port 8765 free. It validates the package hashes and desktop files, extracts the .deb, starts the packaged app, creates a disposable vault and record, reopens the same vault via AppImage extraction and user installation, generates PDF and DOCX exports and confirms the vault stays unchanged after uninstall. All files used for this test are in a temporary home. Use a clean VM for the separate system package installation check.

The release was exercised on Debian 13 x86-64. APT dependency resolution was simulated against the trixie amd64 index. The build host lacks FUSE and cannot set root ownership when unpacking with dpkg. Normal FUSE mounting, privileged apt installation and distribution-specific testing on Kali, Ubuntu and Parrot remain pending.
