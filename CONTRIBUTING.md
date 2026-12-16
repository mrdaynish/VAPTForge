# Contributing to VAPTForge

Use a disposable vault with fictional records. Keep private data, exported reports, recovery files, signing keys and credentials out of commits and issue attachments. For a bug report, include the operating system, package type, steps to reproduce, expected result and observed result. Use synthetic examples.

## Run locally

From the repository root, create a Python 3.12 or 3.13 virtual environment and activate it as described in the [source guide](USER_GUIDE.md#source-and-verification).

```sh
python -m pip install -r requirements.txt httpx
python -m unittest discover -s tests -v
python -m vaptforge serve --open
```

The compiled interface is included. If you edit React or CSS, rebuild the dashboard with Node.js and npm.

```sh
npm --prefix frontend ci
npm --prefix frontend run build
```

Run the [browser and spacing checks](docs/verification.md) after interface changes. Keep screenshots free of personal data and secrets.

## Update documentation

Edit [README.md](README.md) for the project overview and [USER_GUIDE.md](USER_GUIDE.md) for the detailed walkthrough. With Pandoc available, rebuild the offline guide from the repository root.

```sh
python tools/build_guide.py
python tools/check_docs.py
```

Commit the updated HTML and ZIP in `docs/` with the guide source. If you publish a fork, update the download URLs and repository references in the Markdown files and guide builder.

## Check release packages

The [Windows build](docs/build-windows.md) and [Linux build](docs/linux-build.md) notes describe how to rebuild the bundled applications. Application changes require refreshed packages and checksums. The Windows checker compares the portable archive with the application source.

```sh
python tools/check_download.py
```

On a compatible Linux system, run `python linux/check.py` to test the three launch methods. See [verification and release gates](docs/verification.md) before publishing any release.
