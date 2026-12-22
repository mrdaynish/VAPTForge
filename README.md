# VAPTForge

**A local workspace for vulnerability assessment and penetration testing reports.**

Review saved assessment results, attach evidence, assign fixes and record what happened during retesting. VAPTForge runs on your computer and opens in your browser. It works with existing reports and manual observations. It does not scan targets or run exploits.

**5.0.0 release candidate** · Windows and Linux x64 · Single user · [MIT license](LICENSE)

[Download](#download) · [Quick start](#quick-start) · [User guide](USER_GUIDE.md) · [Offline guide (ZIP)](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/docs/VAPTForge-Guide.zip) · [Sample PDF](case-studies/01-portal.pdf)

![VAPTForge dashboard showing seven fictional student portal findings, their severity and the action queue](docs/overview.png)

## Version 5 at a glance

Start in **Insights** to see who owns overdue fixes. Compare possible duplicates, document CVE applicability and link methodology checks to findings. Run **Integrity** before delivery, save the manifest separately and export an executive report.

**Upgrading from v4?** Back up your vault and close v4 first. V5 retains the `.vf4` file format. [Read the migration steps and review workflow](USER_GUIDE.md#upgrade-from-vaptforge-4). These builds are unsigned release candidates.

[View the sample executive PDF](case-studies/05-executive.pdf) · [See Insights](docs/insights.png)

## Download

Choose one package. Each includes Python and the dashboard.

| Platform | Download | Launch |
| --- | --- | --- |
| Windows x64 | [Setup wizard](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/VAPTForge-Setup-x64.exe) | Run the installer, then open **VAPTForge** from Start. |
| Windows x64, portable | [Portable ZIP](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/VAPTForge-Windows.zip) | Extract the entire folder and open `VAPTForge.exe`. |
| Debian-based Linux x64 | [DEB package](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/linux/vaptforge_5.0.0_amd64.deb) | Run the apt commands below. |
| Linux x64, portable | [AppImage](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/linux/VAPTForge-5.0.0-x86_64.AppImage) | Make the file executable and run it. |

**Verify your download** · [Setup SHA-256](downloads/VAPTForge-Setup-x64.exe.sha256) · [Portable ZIP SHA-256](downloads/VAPTForge-Windows.zip.sha256) · [Linux SHA-256](downloads/linux/SHA256SUMS) · [Verification steps](USER_GUIDE.md#installation)

> [!IMPORTANT]
> The packages are unsigned. Native Windows installation and independent security review are pending. Use fictional or sanitized data for evaluation. Back up an existing vault before upgrading.

<details>
<summary><strong>Linux installation commands</strong></summary>

Use an Intel or AMD x64 computer with glibc 2.28 or later. Open a terminal in the download folder and choose one method.

**Debian, Kali or Ubuntu with apt**

```bash
sudo apt install ./vaptforge_5.0.0_amd64.deb
vaptforge
```

**Portable AppImage**

```bash
chmod +x VAPTForge-5.0.0-x86_64.AppImage
./VAPTForge-5.0.0-x86_64.AppImage
```

If FUSE is unavailable, add `--appimage-extract-and-run` to the launch command.

**Install for your account without sudo**

Save [install.sh](downloads/linux/install.sh) beside the matching DEB using **Download raw file**. Keep [uninstall.sh](downloads/linux/uninstall.sh) for removal.

```bash
bash install.sh
"$HOME/.local/bin/vaptforge"
```

See the [Linux guide](docs/linux.md) for prerequisites, data locations and removal.

</details>

### Code signing policy

The current Windows packages are unsigned. We are preparing to apply for free signing through [SignPath.io](https://signpath.io) with a certificate from [SignPath Foundation](https://signpath.org). Approval has not been granted and no endorsement is implied. Keep SmartScreen enabled.

[Code signing policy and privacy](docs/code-signing.md) · [Windows build instructions](docs/build-windows.md)

## Quick start

1. **Open the dashboard.** Leave the launcher running. If the browser does not open, visit [127.0.0.1:8765](http://127.0.0.1:8765).
2. **Protect your records.** Select **Set up vault**, enter a reviewer name and create a passphrase. Choose **Set up recovery** and store the key separately. [How recovery works](USER_GUIDE.md#passphrase-and-recovery-key)
3. **Create a practice workspace.** Choose **New workspace**, name it *Student portal practice* and limit the scope to the supplied fictional records.
4. **Import the [practice CSV](tests/fixtures/access-matrix.csv).** Download the raw file, then select **Import report**. Two matching controls appear in **Assets**. The edit mismatch and pending decision appear in **Findings**.
5. **Review the coordinator edit.** Compare the expected and recorded permission. Explain the business impact, justify the severity and assign a fix. Keep the pending decision under review.
6. **Export a client PDF.** Approve the reviewed fictional finding for external reporting, then select **Reports → Client → PDF → Export PDF**. Expect one finding in the report.

[Follow the field-by-field exercise](USER_GUIDE.md#first-assessment) · [Practice a retest](USER_GUIDE.md#remediation-and-retesting) · [Troubleshooting](USER_GUIDE.md#troubleshooting)

## What you can do

| Task | Workflow |
| --- | --- |
| Define scope | Record authorization, exclusions, asset owners and coverage gaps. |
| Review saved results | Import supported CSV, JSON, HTML, Nessus and XML files. Compare duplicates and recurring observations. |
| Explain risk | Use CVSS 3.1 or 4.0, document business impact and review explicit CVE references against a saved KEV catalog. |
| Prepare evidence | Attach screenshots, redact sensitive areas, verify image hashes and reuse finding templates. |
| Track remediation | Assign owners and deadlines, record risk acceptance and resolve or reopen findings after retesting. |
| Deliver reports | Choose Client, Executive, Technical, Retest, Portfolio or Internal. Export PDF, DOCX, HTML or JSON. |

**Privacy** · Reports are unencrypted. Internal JSON includes all workspace records and history regardless of filters. Review every export before sharing. Use **Settings → Encrypted backup** for recovery.

## Case studies

These fictional assessments show how to support a decision with evidence. Each includes a finished report.

| Case | Decision | Report |
| --- | --- | --- |
| Student portal | Why identical HTTP status codes can hide different permission outcomes | [Client PDF](case-studies/01-portal.pdf) |
| Branch controls | How to prioritize an expired exception and a retention gap | [Client PDF](case-studies/02-branch.pdf) |
| Two retests | Why a partial fix was reopened before closure | [Retest PDF](case-studies/03-retest.pdf) |

[Explore all three cases](case-studies/README.md) for Word reports, HTML examples, portfolio summaries and an isolated training vault.

## Documentation

- **Getting started** · [Windows](docs/windows.md) · [Linux](docs/linux.md) · [First launch](USER_GUIDE.md#first-launch)
- **Assessment** · [Input formats](USER_GUIDE.md#import-and-review) · [Evidence and risk](USER_GUIDE.md#evidence-and-risk) · [Report profiles](USER_GUIDE.md#reports)
- **Vault** · [Passphrase and recovery key](USER_GUIDE.md#passphrase-and-recovery-key) · [Backup and migration](USER_GUIDE.md#backup-and-recovery) · [Operating limits](docs/verification.md)
- **Development** · [Run from source](USER_GUIDE.md#source-and-verification) · [Windows build](docs/build-windows.md) · [Linux build](docs/linux-build.md) · [Contributing](CONTRIBUTING.md)

For offline reading, extract the [illustrated guide ZIP](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/docs/VAPTForge-Guide.zip) and open **VAPTForge-Guide.html**. It includes screenshots, the practice CSV and sample reports.

---

Created by **Mohammad Danish** · [GitHub](https://github.com/mrdaynish) · [LinkedIn](https://www.linkedin.com/in/mrdaynish)

[MIT license](LICENSE) · Bundled third-party components retain their own licenses.
