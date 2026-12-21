# VAPTForge 5.0.0 • Windows x64 release candidate

**Upgrading from v4**  Make a separate encrypted backup and close all running instances. Version 5 retains the .vf4 vault format. Test with a copy and avoid editing it in v4 after upgrading. Open Integrity to check the activity chain. The first new event establishes a baseline for older history.

Mohammad Danish · [GitHub](https://github.com/mrdaynish) · [LinkedIn](https://www.linkedin.com/in/mrdaynish)

This is an unsigned preview. Check the hashes and source. Windows may flag an unknown publisher. Keep Windows protections enabled. The publisher field is descriptive metadata. Native Windows verification and independent review are pending.

## Start

Run the setup wizard for desktop and Start menu shortcuts, or extract the entire portable ZIP to a new folder and start VAPTForge.exe. Keep the runtime and vaptforge directories beside it. Both use the same Windows account's vault. The console must remain open. Visit http://127.0.0.1:8765 if the browser does not open. Press Ctrl+C to stop. The desktop package bundles Python 3.13.12 and dependencies.

## First launch and migration

1. Before upgrading, download a backup from v3 and stop the previous process. Never test an upgrade on your only copy.
2. The Windows data folder is %LOCALAPPDATA%\VAPTForge\private. The old SQLite file is forge.sqlite3. For v3.3 and earlier, copy a backup there under this name before initial setup. Preserve any existing file separately.
3. Select Set up vault. When an older file is found, opt in to copying its records. Choose a passphrase of 8–256 characters and record it separately. Set up a recovery key after unlocking. The reviewer name is a log label. Use a separate Windows account for each operator.
4. Check workspace and archived counts, ownership and a sample finding. The application writes forge.vf4 and leaves the original unencrypted database in place. Protect that copy. Only new v4 activity has field-level change history.
5. In Settings create a separately password-protected backup. Verify it by restoring to an isolated test account. Backups include archived workspaces.

## Recovery

Stop the program. Move the existing forge.vf4 to safe storage before reopening. The setup screen can restore an encrypted .vf4 backup into an empty location. Enter the backup passphrase twice. That passphrase becomes the restored vault password. Stop and move the restored file aside before returning the original. Never combine files manually.

## Limits

For a single operator on a trusted device. One running process per vault. Limit of 64 MB before encryption including encoded images, 5 MB per upload and 10,000 records per engagement. Database access is local. Exports, screenshots, source CLI databases, old copies and browser downloads are outside the vault. Keep those private. Lock explicitly before leaving. Review each external report. Removing an engagement does not erase backups. Uninstall leaves data intact.

The source repository includes build and signing instructions. Verify-Update.ps1 checks future signed installers against independently obtained values. It rejects this unsigned build. There is no background download or automatic installation.

VAPTForge code is MIT licensed. See LICENSE, THIRD-PARTY.txt, runtime/LICENSE.txt and individual dist-info licenses. The unmodified cvss Python package is distributed as replaceable source under LGPLv3+. Its source and license are in runtime/packages. Edit vaptforge/static/contact.js to display a public email address.

## Passphrase and recovery key

**Before you forget your passphrase**, open **Settings → Set up recovery**. Without a workspace, choose **Set up recovery** after signing in. Confirm your current passphrase and choose **Generate recovery key**. Store the entire key in a password manager or on paper in a secure location away from this computer. The app displays it once. Never include the key in reports, messages, screenshots or a repository.

**Forgot your passphrase?** Choose **Unlock vault → Forgot passphrase?** Enter the saved key and a new passphrase twice. Choose **Reset passphrase**, sign in again, and create a new recovery key. To change a known passphrase, use **Settings → Change passphrase** instead. Both operations re-encrypt your current records, sign you out and invalidate the old key for the current vault.

The vault needs its matching local recovery file (for example, `forge.vf4.recovery` beside `forge.vf4`) and your separately saved key. Leave that file in place. A key cannot restore lost vault data or unlock a separate backup. Restoring a backup creates a new vault identity. Set up recovery again. A previous vault copy with its matching recovery file can still be opened with its old credentials. If a key was exposed, change the passphrase, secure old copies and enroll a new key.

If you never set up recovery or lose the key or recovery file, your options are the original passphrase or a separately encrypted backup with its own known passphrase. Restore backups in an empty profile and keep the current vault intact. There is no email reset or master key.

New vaults, changes, resets and new backups require 8–256 characters, including uppercase, lowercase, a number and a symbol. Aim for 15 or more unique characters. Older vaults and backups still accept their original passphrases.
