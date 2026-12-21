# VAPTForge 5.0.0 • Linux x86-64

**Upgrading from v4**  Make a separate encrypted backup and close all running instances. Version 5 retains the .vf4 vault format. Test with a copy and avoid editing it in v4 after upgrading. Open Integrity to check the activity chain. The first new event establishes a baseline for older history.

Choose one installation method. The same local data directory is used by the Debian, AppImage and per-user editions. All include Python 3.12.16, the compiled dashboard and Python packages. No pip, Node.js, subscription or network download is needed to start the application. Use a 64-bit Intel/AMD Linux system with glibc 2.28 or newer and a modern browser. This preview is unsigned.

## Debian and derivatives

From the folder containing the .deb file run the following.

```bash
sudo apt install ./vaptforge_5.0.0_amd64.deb
vaptforge
```

Launch from Applications or the terminal as your regular account. Keep the terminal open. If necessary open http://127.0.0.1:8765. Stop with Ctrl+C. To remove the system package, use `sudo apt remove vaptforge`. Package installation may require access to your distribution repositories for missing system libraries.

## Portable AppImage

```bash
chmod +x VAPTForge-5.0.0-x86_64.AppImage
./VAPTForge-5.0.0-x86_64.AppImage
```

Without FUSE, run `./VAPTForge-5.0.0-x86_64.AppImage --appimage-extract-and-run`. Allow space for temporary extraction. The directory must permit execution. Stop the app before moving or removing the AppImage.

## Per-user installation without sudo

Extract the Linux kit, then run these commands inside its folder. The scripts require dpkg-deb and GNU coreutils. Keep install.sh and the matching .deb together. The script verifies the package hash before extracting it. It installs a menu shortcut and a command in ~/.local/bin. Rerun it after stopping the app to reinstall. Keep your own files out of the managed program directory ~/.local/lib/vaptforge.

```bash
sha256sum -c SHA256SUMS
bash install.sh
"$HOME/.local/bin/vaptforge"
```

If your shell already includes ~/.local/bin in PATH, just use `vaptforge`. To uninstall, stop VAPTForge and run `bash uninstall.sh` as the same account. This only removes the script installation. If multiple installations exist, the first matching command in PATH wins.

## Vault and migration

The default vault is ~/.local/share/vaptforge/private/forge.vf4. An absolute XDG_DATA_HOME replaces ~/.local/share. Use `vaptforge --data-path` to see the exact location. For a manual browser launch use `vaptforge --no-browser`. Use only one instance at a time. All removal methods keep your user data.

Before switching from source or Windows, create an encrypted backup under Settings. On an empty Linux profile select Set up vault → Restore from an encrypted backup. Choose the .vf4 backup and enter its passphrase twice. Set up a recovery key after unlocking. If a vault exists, stop the program and preserve it separately before restoring. For v3 data place a copy of the old forge.sqlite3 in the Linux vault directory before first initialization and opt into migration. The old database remains unencrypted. Keep reports, legacy files and backups private.

The release is intended for single-user evaluation with authorized or fictional data. Independent review and tests on individual distributions remain pending. The application and sample cases are distributed separately.

Mohammad Danish · [GitHub](https://github.com/mrdaynish) · [LinkedIn](https://www.linkedin.com/in/mrdaynish)

The application code uses the MIT license. Bundled libraries retain their licenses. See LICENSE, THIRD-PARTY.txt, AppImage-LICENSE.txt, python/lib/python3.12/LICENSE.txt and the packages' dist-info directories. The cvss package is included as replaceable source.

## Passphrase and recovery key

**Before you forget your passphrase**, open **Settings → Set up recovery**. Without a workspace, choose **Set up recovery** after signing in. Confirm your current passphrase and choose **Generate recovery key**. Store the entire key in a password manager or on paper in a secure location away from this computer. The app displays it once. Never include the key in reports, messages, screenshots or a repository.

**Forgot your passphrase?** Choose **Unlock vault → Forgot passphrase?** Enter the saved key and a new passphrase twice. Choose **Reset passphrase**, sign in again, and create a new recovery key. To change a known passphrase, use **Settings → Change passphrase** instead. Both operations re-encrypt your current records, sign you out and invalidate the old key for the current vault.

The vault needs its matching local recovery file (for example, `forge.vf4.recovery` beside `forge.vf4`) and your separately saved key. Leave that file in place. A key cannot restore lost vault data or unlock a separate backup. Restoring a backup creates a new vault identity. Set up recovery again. A previous vault copy with its matching recovery file can still be opened with its old credentials. If a key was exposed, change the passphrase, secure old copies and enroll a new key.

If you never set up recovery or lose the key or recovery file, your options are the original passphrase or a separately encrypted backup with its own known passphrase. Restore backups in an empty profile and keep the current vault intact. There is no email reset or master key.

New vaults, changes, resets and new backups require 8–256 characters, including uppercase, lowercase, a number and a symbol. Aim for 15 or more unique characters. Older vaults and backups still accept their original passphrases.
