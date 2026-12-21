# Build and sign VAPTForge for Windows x64

## Automatic builds

Keep the hidden .github/workflows directory when uploading the source. In GitHub Actions run **Windows desktop release** to build and test on a temporary Windows runner. The manual run produces a downloadable artifact. A matching version tag such as v5.0.0 also creates a draft release after the checks pass. Review the artifacts before publishing. The hosted workflow builds unsigned files without access to signing credentials.

The Windows checks run the extracted application from a path containing spaces, check the local dashboard and API, install the setup package silently and repeat the startup checks. They then uninstall it and check that the database remains. Run the smoke script only on a clean GitHub-hosted Windows runner.

## Local builds

Use Python 3.13, Node 22, Zig 0.13.0 and NSIS 3.11 or compatible with zig and makensis on PATH. Run from the repository root with a clean virtual environment. The build replaces dist/VAPTForge and the desktop files in downloads. Preserve any signed releases separately.

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
python -m pip install -r requirements.txt httpx
python -m unittest discover -s tests
python tools/build_download.py
python tools/check_download.py
```

The builder checks the embedded Python archive against a fixed SHA-256 and installs only the Windows x64 wheels pinned in windows/requirements.lock. Keep the runtime and dependencies updated together. Source installs and Docker use requirements.txt. To change release versions, update the launcher resources, desktop and UI labels, installer and documentation together. Keep the app.ico file in sync with app.svg.

## Optional public signing

Obtain a trusted code-signing certificate with signing access on your Windows build machine. Keep private keys out of Git, ZIPs and build logs. Install the Windows SDK and open a developer PowerShell with signtool on PATH. Use the certificate in CurrentUser/My and your provider’s RFC 3161 timestamp endpoint. Provide the actual thumbprint and URL when prompted.

```powershell
$env:VAPT_SIGN_THUMBPRINT = Read-Host 'Certificate thumbprint'
$env:VAPT_TIMESTAMP_URL = Read-Host 'Provider HTTPS timestamp URL'
python tools/build_download.py
python tools/check_download.py
Get-AuthenticodeSignature .\dist\VAPTForge\VAPTForge.exe
Get-AuthenticodeSignature .\downloads\VAPTForge-Setup-x64.exe
```

The builder signs the launcher before packaging and signs Setup before generating checksums. It stops on a signing or verification error. Confirm both results show Valid and the expected signer. The generated uninstaller and loose application files do not receive your signature. For broad distribution prefer the signed installer, verify its signature and protect the installed files. Signing does not guarantee SmartScreen reputation. The default hosted workflow regenerates unsigned files, so distribute the signed outputs from the trusted build separately.

See [Microsoft SignTool](https://learn.microsoft.com/windows/win32/seccrypto/signtool) and [SignPath Foundation eligibility](https://signpath.org/terms). Foundation approval is independent and requires its own build integration.
