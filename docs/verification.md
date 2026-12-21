# Verification and operating limits

## Local checks

- The Python suite contains 37 inherited tests and nine version 5 regression tests. New coverage includes closing failed SQLite connections, normalized imports, duplicate review, severity scoring, a closure gate, task history, image integrity, export separation, a 10,000-row parsing test, stale revisions, read-only migration, lock, backup and tamper rejection.
- Browser checks used Chromium on Linux with a disposable vault. They covered setup and inline validation, import, finding creation, CVSS calculation, image masking and save, report download, encrypted backup, locking and reopening. All 13 dashboard destinations opened. Eight views were checked for overflow at 390 pixels. These checks do not replace manual keyboard, screen reader, zoom or device testing.
- Run `python tools/check_download.py` to verify the committed archive, executable machine types, source parity and checksums. The Windows workflow also starts the app, initializes a disposable vault, opens it after installation and checks retention after uninstall. Confirm that workflow passes before release.

## Data design

The dashboard has one active browser session per process. Opening another invalidates the previous token. Reviewer names are self-declared activity labels, not authenticated user identities. The single-user activity log is editable by a person controlling the vault or source. It is not an independent or immutable audit log.

The v4-compatible vault stores a versioned JSON snapshot encrypted with AES-256-GCM using a new random 96-bit nonce per write and an scrypt-derived key with a random 128-bit salt, N=32768, r=8, p=1. Updates replace a ciphertext file. Backups have their own salt and passphrase. Unlocking holds records and key material in memory. Explicit locking closes the session. Automatic inactivity expiry is checked periodically and on requests. Browser memory, crash dumps, OS swap, screen captures and plaintext exports remain outside these controls.

Use one trusted Windows account, browser profile and application process per vault. Use a local filesystem with hard-link support such as NTFS. Keep the service on loopback. Do not expose it on a shared network. Review photographs, report metadata and filenames for private details. Only the edited screenshot is saved, with a SHA-256 of its saved PNG. No OCR or automatic secret detection is performed. Reports should be reviewed before distribution. The retention date is a reminder. Permanent removal affects the active vault only, not copies or physical disk remnants.

## Release gates

- Test install, restore, upgrade, uninstall and reinstallation on physical Windows 10/11 x64 or equivalent supported test runners. Check long paths and Unicode usernames. Confirm browser launch and PDF fonts with the target languages.
- Commission a separate security and cryptographic review before using confidential client data. Review dependencies, restore procedures, access assumptions and failure recovery.
- Obtain trusted publisher credentials, sign and timestamp the release and verify it independently. The included verifier rejects unsigned packages and requires a trusted fingerprint from a separate source. No auto-installer or background updater is enabled.
- Benchmark report generation, vault memory and UI responsiveness at representative sizes. The 10,000-row importer test is not a 10,000-page PDF or load guarantee. The single-process implementation rewrites the encrypted snapshot on changes.

### Reproduce the browser check

Run from a disposable checkout after installing the app dependencies. Install Playwright and its Chromium binary with `python -m pip install playwright` and `python -m playwright install chromium`. Run `python tools/check_browser.py`. It uses a temporary copy of the training vault and localhost port 8964. Do not use a port occupied by another service.

## Recovery design

After current-passphrase verification, the app generates a random 256-bit secret and shows it once. AES-GCM wraps the vault key with that secret. The local recovery envelope contains the vault header, a 96-bit nonce, authentication tag and wrapped key. The vault header including the salt is authenticated. Replacing the recovery file alone does not rotate the underlying vault key. For suspected exposure, change the passphrase and protect old copies. Recovery authenticates both the envelope and the current vault before committing the re-encrypted file with a fresh salt. Backups remain independent. This implementation has not received independent cryptographic review.

## Spacing checks

Run `python tools/check_spacing.py` with the same browser dependencies as the browser check and local port 8965 available. The test uses a temporary training vault. It measures layout at 320, 390, 768, 1024, 1280 and 1440 pixels, checks the gap under Assessment scope and creates, expands and reuses a template. Set VF_SCREEN_DIR to an existing temporary directory for screenshots.


## V5 acceptance checks

Run from the repository root with Python 3.12, the requirements and httpx installed. Install Playwright and Chromium separately for browser checks. Set VAPT_CHROMIUM to a local executable if necessary.

```sh
python -m unittest discover -s tests -v
python tools/check_browser.py
python tools/check_spacing.py
python tools/check_download.py
python linux/check.py
python tools/check_docs.py
```

The browser tests work on a temporary copy of the training vault. Linux checks require a Debian-family system with dpkg-deb and desktop-file-utils. Windows executable structure and packaged code parity can be checked from Linux. Native Windows startup and uninstall require the Windows smoke job on a clean runner.

A sibling lock guards cooperating writers across the final file check and replacement. It does not make shared storage safe. The manifest is unsigned and contains pseudonymous hashes. Treat it as sensitive. A prior saved copy of the vault can still be restored. Local application throttling resets when the service restarts.
