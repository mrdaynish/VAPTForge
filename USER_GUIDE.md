# VAPTForge user guide

[Back to README](README.md) · [Download the offline guide](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/docs/VAPTForge-Guide.zip)

Extract the ZIP and open **VAPTForge-Guide.html** in your browser. The screenshots, practice files and sample reports work offline. Software downloads and external links require internet access.

## Contents

1. [Choose a download](#choose-a-download)
2. [Installation](#installation)
3. [First launch](#first-launch)
4. [First assessment](#first-assessment)
5. [Features and use cases](#features-and-use-cases)
6. [Import and review](#import-and-review)
7. [Evidence and risk](#evidence-and-risk)
8. [Remediation and retesting](#remediation-and-retesting)
9. [Reports](#reports)
10. [Case studies](#case-studies)
11. [Passphrase and recovery key](#passphrase-and-recovery-key)
12. [Backup and recovery](#backup-and-recovery)
13. [Troubleshooting](#troubleshooting)
14. [Source and verification](#source-and-verification)

## Choose a download

Choose **one** option for your computer. The packaged app includes Python and the dashboard. You don't need a development environment. In a source checkout, the same files are in `downloads/` and `downloads/linux/`.

| Your computer | Download | Choose this when |
|---|---|---|
| Windows x64 | [Setup wizard](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/VAPTForge-Setup-x64.exe) | You want a Start menu shortcut. |
| Windows x64 | [Portable ZIP](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/VAPTForge-Windows.zip) | You prefer to extract and launch the app yourself. |
| Debian-based Linux x64 | [DEB package](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/linux/vaptforge_5.0.0_amd64.deb) | You use apt and have administrator access. |
| Linux x64 | [AppImage](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/linux/VAPTForge-5.0.0-x86_64.AppImage) | You want a portable file. |
| Linux x64 without sudo | [install.sh](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/linux/install.sh) and the DEB above | Keep both together. Save [uninstall.sh](https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/downloads/linux/uninstall.sh) for removal. |

> **Before you run it** — These builds are unsigned. Use fictional or sanitized data while evaluating. Independent security review and full native installation checks are pending. Keep OS protections enabled. If you already use VAPTForge, [back up your vault](#backup-and-recovery) before changing versions.

## Installation

### Windows

1. Download the setup file or portable ZIP. In PowerShell, open the download folder and run the matching command below. Compare the entire hash with the [installer checksum](downloads/VAPTForge-Setup-x64.exe.sha256) or [ZIP checksum](downloads/VAPTForge-Windows.zip.sha256). Stop if it differs. A matching checksum alone cannot establish publisher identity.
2. For setup, run **VAPTForge-Setup-x64.exe**, finish the wizard and open **VAPTForge** from Start. If Windows blocks it or you cannot establish trust, stop and review the source.
3. For portable use, choose **Extract All**. Open **VAPTForge.exe** inside the extracted folder. Keep the runtime and application folders beside it.
4. Leave the console open while working. Continue to [First launch](#first-launch).

**Setup checksum**

```powershell
Get-FileHash .\VAPTForge-Setup-x64.exe -Algorithm SHA256
```

**Portable checksum**

```powershell
Get-FileHash .\VAPTForge-Windows.zip -Algorithm SHA256
```

### Linux

Use an Intel or AMD 64-bit system with glibc 2.28 or later. Open a terminal **in the folder containing your download**. Run `sha256sum` followed by your downloaded filename and compare with [Linux checksums](downloads/linux/SHA256SUMS). If you downloaded both packages and SHA256SUMS, run `sha256sum -c SHA256SUMS`. Stop on a mismatch.

**Debian, Kali or Ubuntu with apt** — Install system-wide, then launch as your regular user. Missing system libraries may require a network connection.

```bash
sudo apt install ./vaptforge_5.0.0_amd64.deb
vaptforge
```

**AppImage** — Allow execution once, then launch the file.

```bash
chmod +x VAPTForge-5.0.0-x86_64.AppImage
./VAPTForge-5.0.0-x86_64.AppImage
```

If FUSE is unavailable, use the extraction mode instead.

```bash
./VAPTForge-5.0.0-x86_64.AppImage --appimage-extract-and-run
```

**Current user only** — Keep the matching DEB and install.sh in the same folder. The script needs dpkg-deb and GNU coreutils. It verifies the DEB and creates a menu shortcut.

```bash
bash install.sh
"$HOME/.local/bin/vaptforge"
```

### Upgrade from VAPTForge 4

Before installing, open **Settings → Encrypted backup**, save a backup with a separate passphrase and close the old app. Test the upgrade with a copy. V5 reads the existing `.vf4` vault. A new activity entry establishes a baseline for older history. Editing that file with v4 afterward can leave gaps in the chain. To roll back, use your untouched v4 copy.

### Review an engagement in version 5

1. **Settings → Vault access** lets you create, replace or disable recovery. Disabling removes the local recovery file. It cannot erase copies saved elsewhere. If the old key may have leaked, change the passphrase and create a fresh recovery key. Five failed attempts on the same protected action trigger a temporary wait within the running process. This cannot prevent offline password guessing.
2. **Insights → Duplicate review** separates title matches from suggestions based on a shared CVE or normalized title on the same asset. Compare both observations. Keep distinct issues separate, or merge with a written reason. A merge removes the candidate from active totals and retains its history. Back up first because the interface has no undo. Clear outdated title matches after changing an asset or title.
3. **Reports → Executive** includes overdue work, high and critical counts, missing assignments, deadlines and the top eight owner groups. Approve findings first. Totals follow the eligible selection. Methodology totals cover the whole engagement. Review client-facing fields manually before sharing. Portfolio exports exclude this additional detail.
4. **Advisories** shows explicit CVE references. Import a local KEV JSON snapshot and inspect its filename, timestamp and SHA-256. Search by CVE, product or vendor. Record applicability and the reason. Use **Needs review only** to find pending or stale decisions. Changes to the associated bulletin or finding context can flag a decision for review. The catalog deadline is distinct from your own due date. Search **Knowledge base** by category, title or CWE to reuse guidance.
5. **Methodology** shows completed, blocked and excluded checks. Open a check to assign an owner and date. For VF-003 enter 3 as the linked finding number. Completed checks without a reference or linked finding appear under missing evidence. Excluded items do not count toward the denominator.
6. **Integrity → Verify workspace** checks the activity chain and attachment bytes. Investigate a failure before exporting. Keep a separately stored JSON manifest to compare revisions. Record fingerprints describe the current snapshot. They do not independently verify that it is the latest one. The chain cannot establish the identity of a reviewer or prove that earlier history was authentic.
7. **Insights** shows active findings by age and owner. Select an owner to inspect the matching active findings. Age starts at the first observation. A reopened finding keeps that date. Review overdue risk acceptances separately from active work.
8. **Findings** reuses searchable record text during filtering. Import matching uses an index to handle repeated observations. The vault still saves a complete encrypted snapshot. Keep to one user and one process per local vault.
9. **Before distribution**, run the test suite and package checks described in the verification notes. Test a clean install and backup restoration with disposable data on your target system. The included builds are unsigned.

[Open the fictional executive report](case-studies/05-executive.pdf)

![Insights for the fictional student portal](docs/insights.png)

## First launch

1. Wait for the browser to open. If needed, visit [the local dashboard](http://127.0.0.1:8765). Keep the service on this computer. Use one process and one dashboard tab per vault.
2. Select **Set up vault**. If you have a backup, follow [recovery](#backup-and-recovery) before creating a new vault.
3. Enter a reviewer name, choose a passphrase of 8–256 characters with uppercase, lowercase, a number and a symbol, repeat it and select **Create vault**. Store it safely and [set up recovery](#passphrase-and-recovery-key). The reviewer name labels activity and does not verify identity.
4. Select **New workspace**. For later engagements, use the same button in the sidebar. Enter a unique name and the assessment scope. Save with **Create workspace**.
5. Select **Settings → Auto-lock** to choose an inactivity interval. Always use **Lock vault** before leaving. To stop the local service, press **Ctrl+C** in its console.

![Welcome page with the Create workspace button](docs/welcome.png)

## First assessment

Follow this fictional example to create a client PDF from four saved permission decisions. No live target is required.

### 1. Define the boundary

Create a workspace called **Student portal practice**. Enter “Review the four supplied draft and decision records only. Exclude live systems and real student data.” Under **Engagement → Edit engagement**, record the client as Fictional College, the authorization reference as TRAINING-01 and the dates of the exercise. Save changes.

![First workspace with scope, import and manual entry actions](docs/start.png)

Open **Dates, exclusions and report branding** below Assessment scope to enter additional details.

![New engagement form with the assessment scope and optional details](docs/workspace.png)

### 2. Import four rows

Save [access-matrix.csv](tests/fixtures/access-matrix.csv) using **Download raw file** on GitHub. Choose **Import report → Choose report**, select the CSV and press **Import**. Open **Assets** and **Findings** to verify the split. The screenshots show an expanded example, so totals there will differ.

| Saved action | Expected | Observed | Where it goes |
|---|---|---|---|
| Student A reads own draft | Allow | Allow | Assets, matching control |
| Student B reads A’s draft | Deny | Deny | Assets, matching control |
| Coordinator edits answers | Deny | Allow | Findings, review the mismatch |
| Coordinator sets a decision | Allow | Pending | Findings, keep under review |

Both reads returned HTTP 200. The recorded business outcome distinguishes them. A pending outcome alone cannot establish that the decision succeeded or failed.

### 3. Review the edit

Under **Findings**, open the coordinator edit and expand **Original evidence**. Compare the actor, owner, expected rule and recorded action. Use these illustrative values for the fictional exercise.

| Field | Example entry |
|---|---|
| Decision | Confirmed |
| Technical severity | Medium |
| Business impact | A coordinator could change the answers used in a placement decision. |
| Severity justification | The record shows an integrity change within one workflow. It provides no evidence of wider access or disclosure. |
| Remediation owner | Registrar applications |
| Remediation | Restrict answer changes to the student owner. Preserve the coordinator’s decision permission. |
| Review note | Compared the recorded edit with the owner-only editing rule in TRAINING-01. |
| Client-safe evidence summary | The supplied role review recorded a permitted answer change for a role limited to decisions. |

Leave **Approved for external reports** at **No** while drafting. Select **Save review**. Open the pending decision separately, choose **Under review**, explain which final outcome is missing in **Review note** and save.

![Review form with evidence and severity fields](docs/review.png)

### 4. Produce the first report

Reopen the confirmed edit. Read the title, asset, impact, summary and recommended action. For this fictional record only, set **Approved for external reports → Yes**, add a review note explaining the approval and save. Open **Reports → Client → PDF**. Clear **Use Findings filters** if selected. Leave images off. Check the preview, then select **Export PDF**.

**Expected result** — One approved finding appears. The pending decision and two inventory rows stay out. Open the downloaded file and check its contents. Compare the structure with the [expanded portal PDF](case-studies/01-portal.pdf). Continue to [Remediation and retesting](#remediation-and-retesting) to practice closure.

## Features and use cases

| I need to… | Open | What to do |
|---|---|---|
| Plan a review | Overview, Engagement | Check the active workspace. Record scope, dates, exclusions, limitations, audience and branding. |
| Reconcile a register | Assets | Add an asset, assign a responsible team, set criticality and mark the boundary. |
| Explain gaps | Methodology | Record evidence, completed checks, exclusions and blockers. |
| Triage existing reports | Findings | Search by ID, asset or evidence. Compare duplicates and recurring items. |
| Prepare supporting material | Evidence | Redact images, add captions and check the saved image hash. |
| Explain priorities | Risk, Advisories | Review technical severity alongside business context and saved catalog matches. |
| Reuse writing | Knowledge base | Adapt a starting template to the specific observation. |
| Track fixes | Remediation, Retesting | Assign ownership, identify overdue work and record the outcome. |
| Deliver results | Reports, Activity log | Export by audience and compare changes with an earlier snapshot. |

VAPTForge works with supplied records. It does not scan systems, perform exploitation or independently verify a vulnerability. Use only material you have permission to process.

### Move between pages and findings

Press **Ctrl+K** (or **Command+K**) inside an unlocked workspace, or choose **Quick find**. On a phone, use the magnifying glass in the top bar. Type a page name, finding ID, title or asset. Use the arrow keys and Enter to open a match. Escape closes the dialog. Results stay within the current workspace.

![Quick find with results from the fictional portal](docs/quick.png)

On **Overview**, hover over a severity or focus it with Tab to see its count in the ring. Select it to see the matching active findings. In **Findings** on small screens, choose **Filters**, select a value, then collapse the filters to keep reading. Select **Reset** to return to the full list. Motion effects respect the reduced motion setting on your device.

## Import and review

**Supported files** — Access Matrix CSV, ReconDiff HTML, AdvisoryCheck HTML, manual JSON arrays, Nessus v2, Burp issues XML, ZAP XML, OpenVAS results and Nmap inventory XML. Use **Import report** for saved results. Preserve original files separately because importers retain selected fields.

- **Manual entry** — Choose **Add finding**. Supply a title, affected asset and original evidence. Choose **Inventory** for context or **Finding** for a decision. Select **Save finding**.
- **Manual JSON** — Save the array below as a UTF-8 file ending in .json. Import it in a separate practice workspace. Each item needs a title, asset and evidence.
- **Inventory** — Nmap entries and matching Access Matrix rows appear as inventory. Check boundaries under **Assets** before drawing conclusions.
- **Repeat imports** — The app compares normalized title and asset, source and evidence. An identical file is skipped. Matching rows in a different file add sightings. A previously closed, dismissed or accepted item may be flagged as recurring. Reassess it before changing the decision.
- **Possible duplicates** — In **Findings → Group by → Duplicates**, compare both records and their sources. Use **Merge into** only for the same underlying issue. Choose **Keep separate** when owners, causes or remedies differ. Back up before merging.

```json
[
  {
    "title": "Retention policy review",
    "asset": "Practice log archive",
    "evidence": "The supplied policy requires 30 days. The configuration summary records seven days."
  }
]
```

[Manual JSON](tests/fixtures/manual.json) · [Sample Nessus file](tests/fixtures/training.nessus) · [ReconDiff example](tests/fixtures/recondiff.html) · [AdvisoryCheck example](tests/fixtures/advisorycheck.html)

![Findings list with search and grouping controls](docs/findings.png)

## Evidence and risk

### Record coverage

Under **Assets → Add asset**, enter its name, responsible team, criticality and boundary. Leave uncertain scope at **Pending confirmation**. In **Methodology**, open a check or use **Add check**. Select **Completed**, **Blocked** or **Not applicable** and record the outcome or reason with an evidence reference. Leave unreviewed items **Pending**. Coverage includes assessment planning, host and network auditing, host and network testing, web application testing and delivery.

### Attach a screenshot

Open **Evidence**. Choose a specific **Linked finding** to enable **Add image**. Select it, choose a PNG or JPEG, set its purpose and enter a caption. Use **Redact** and drag over sensitive areas. **Highlight** calls attention to a region and leaves it readable. Inspect the result before **Save image**. Reopen the saved image and check its SHA-256 verification. Only the edited PNG is saved in the vault. Keep authorized originals separately. Review every image before including it in an export.

### Justify a rating

In the finding editor, expand **Risk, CVSS and classification**. Paste a complete CVSS 3.1 or 4.0 vector or use **Build a base vector**. Choose metrics supported by the record. Explain any severity override. Record the business consequence and its context separately. For example, two similar configuration exceptions can have different priorities if only one affects a critical records service. Use **Risk** to review both dimensions.

### Review advisories and templates

In **Advisories → Load catalog**, select a saved KEV JSON file. Practice with the [fictional catalog](tests/fixtures/catalog.json). It contains CVE-2099-10001. Add that exact fictional ID to the original evidence of a new practice finding to see how references are matched. A match is a review prompt. Check applicability against supplied product and version records. If there is no local match, check the catalog date and the evidence before drawing a conclusion.

In **Knowledge base**, choose **Use template** on one of the five starting examples or create a workspace entry with **New template**. Replace generic descriptions, impact and recommendations with evidence from this engagement. Remove unsupported claims before saving.

To add your own entry, enter **Template title** and **Recommendation**, then select **Save changes**. Category, classification, description and other guidance are optional. Expand **Guidance** to review a saved recommendation before choosing **Use template**.

![Knowledge base cards showing an expanded recommendation](docs/templates.png)

![New template form](docs/new-template.png)

## Remediation and retesting

![Remediation board organized by decision](docs/remediation.png)

Open a finding, select the next **Decision**, supply the required fields and choose **Save review**. Each update needs a review note of at least eight characters. The dropdown only shows permitted next decisions.

| Decision | What to record |
|---|---|
| Open → Under review | Identify the missing evidence and who can provide it. |
| Open or Under review → False positive | Explain the contradiction. Return to Under review if evidence changes. |
| Confirmed | Select a rated severity, business impact and severity justification. |
| In progress | Add an owner and remediation. Set a due date for tracking. |
| Ready for retest | Keep the owner and remedy. Record what the team says changed. |
| Resolved or Reopened after retest | Supply the retest date, implemented change, fresh evidence and a decision note. |
| Risk accepted | Record the approver, approval reference and acceptance review date. Reopen if circumstances change. |

### Finish the portal exercise

1. Move the edit from **Confirmed** to **In progress**, then **Ready for retest**, saving a note each time. Open **Retesting** and select the item.
2. For this exercise, assume a new fictional review records both required outcomes. Choose **Resolved**. Enter today’s date, “Owner-only edit rule applied” under **Change implemented**, and “Student answers stayed unchanged after the coordinator review. Decision recording still succeeded.” under **Updated evidence**.
3. Add “Both acceptance criteria passed in the supplied follow-up record.” as the review note. Save and inspect **Decision history**. If a criterion failed, choose **Reopened** and document the failed outcome instead.
4. For a retest export, confirm external approval and review the new text again. In **Reports**, choose **Retest**. Check that the outcome and evidence are correct before sharing.

The date cannot be in the future. When leaving Ready for retest for Resolved or Reopened, enter at least 10 characters for the implemented change, 16 for new evidence and 12 for the note. The new evidence must differ from the original. Never use simulated outcomes for real work.

## Reports

![Report profiles and format controls](docs/reports.png)

Choose **Reports**, an audience, a format and a theme (Indigo, Marine or Graphite). If you came from a filtered findings list, check **Use Findings filters**. Review the preview count, select **Export** for your chosen format and inspect the finished document.

| Audience | When to use it | Check before sharing |
|---|---|---|
| Client | Handoff to the engagement contact | Scope, client-safe evidence, impact and recommended actions |
| Executive | Brief a decision maker | Business priorities, impact and ownership |
| Technical | Supply engineering detail | Classification, vector, justification and image contents |
| Retest | Document verification | Ready for retest, Reopened or Resolved records and evidence |
| Portfolio | Prepare a sanitized example | Numbered entries, severity and status. Get permission even for aggregate data. |
| Internal | Preserve private review context | Original evidence, notes and history. Keep inside the engagement. |

External profiles require **Approved for external reports → Yes** and a decision of Confirmed, In progress, Ready for retest, Reopened, Resolved or Risk accepted. Retest narrows that list further. Inventory, merged secondary records, open items, false positives and pending reviews stay out of external profiles.

**PDF** is for fixed-layout delivery. **DOCX** is editable. **HTML** is a static report. **JSON** is for structured comparison. The optional image switch includes all images linked to included findings where supported. Inspect each attachment first.

> **Exports are unencrypted.** Internal JSON includes full workspace records and history even with filters. It excludes binary image data. Use a vault backup for recovery.

### Compare two reviews

Export **Internal → JSON** before making changes. Store it privately. After updating decisions, open **Activity log → Earlier snapshot** and select that same workspace’s previous JSON. Review changes to decisions, dates and ownership. Use **Filter activity** to find an event and expand its row to see changes. The log is a local working history. Anyone controlling the vault and code can alter it.

![Activity log showing separate engagement events](docs/activity.png)

## Case studies

These fictional cases show how to explain a decision in a report or interview. Identify them as simulations. Each PDF below is a finished example.

### 01 · Student portal permissions

**Question** — Can coordinators alter student answers? Two reads have identical HTTP status codes but different business decisions. The coordinator edit succeeded despite an owner-only rule.

**Finding** — The evidence supports an integrity issue. It does not establish disclosure. The pending decision needs a final outcome. Assign the edit to Registrar applications and request dated evidence that answers remain unchanged while decisions still work.

[Portal client PDF](case-studies/01-portal.pdf) · [Portal Word report](case-studies/01-portal.docx) · [Portal portfolio JSON](case-studies/01-portal-portfolio.json)

### 02 · Branch controls

**Question** — Which discrepancy needs attention first? A gateway appears in the inventory. A separate record shows an expired transport exception affecting business records. Retention is seven days against a thirty-day policy, with secondary archiving available.

**Decision** — Keep the gateway as inventory. Prioritize the expired exception with Infrastructure. Give Operations the retention gap and request dated configuration evidence for each. Secondary archiving reduces immediate impact but does not prove policy compliance.

[Branch client PDF](case-studies/02-branch.pdf) · [Branch Word report](case-studies/02-branch.docx) · [Branch portfolio JSON](case-studies/02-branch-portfolio.json)

### 03 · A fix that needed two retests

**Question** — Has case text disappeared from both log destinations? After the first correction, the primary output contained only identifiers while the secondary still contained case text.

**Decision** — Reopen and retain the failed result. Resolve only after dated evidence shows identifiers alone in both outputs. The history should explain why the first correction fell short.

[Retest PDF](case-studies/03-retest.pdf) · [Retest Word report](case-studies/03-retest.docx) · [Retest portfolio JSON](case-studies/03-retest-portfolio.json)

[Explore all three cases in an isolated training vault](case-studies/README.md). The training passphrase is public. Never add private material to the example vault.

## Passphrase and recovery key

**Before you forget your passphrase**, open **Settings → Set up recovery**. Without a workspace, choose **Set up recovery** after signing in. Confirm your current passphrase and choose **Generate recovery key**. Store the entire key in a password manager or on paper in a secure location away from this computer. The app displays it once. Never include the key in reports, messages, screenshots or a repository.

**Forgot your passphrase?** Choose **Unlock vault → Forgot passphrase?** Enter the saved key and a new passphrase twice. Choose **Reset passphrase**, sign in again, and create a new recovery key. To change a known passphrase, use **Settings → Change passphrase** instead. Both operations re-encrypt your current records, sign you out and invalidate the old key for the current vault.

The vault needs its matching local recovery file (for example, `forge.vf4.recovery` beside `forge.vf4`) and your separately saved key. Leave that file in place. A key cannot restore lost vault data or unlock a separate backup. Restoring a backup creates a new vault identity. Set up recovery again. A previous vault copy with its matching recovery file can still be opened with its old credentials. If a key was exposed, change the passphrase, secure old copies and enroll a new key.

If you never set up recovery or lose the key or recovery file, your options are the original passphrase or a separately encrypted backup with its own known passphrase. Restore backups in an empty profile and keep the current vault intact. There is no email reset or master key.

New vaults, changes, resets and new backups require 8–256 characters, including uppercase, lowercase, a number and a symbol. Aim for 15 or more unique characters. Older vaults and backups still accept their original passphrases.

![New passphrase checklist](docs/password.png)

## Backup and recovery

1. In **Settings → Encrypted backup**, choose and confirm a separate backup passphrase. Select **Download backup**. Move the .vf4 file to protected storage. The backup includes archived workspaces.
2. Test recovery in an empty account. For a move between Windows and Linux, transfer the encrypted backup privately. Stop the old process. If the destination already has a vault, preserve it separately before proceeding. Vault files cannot be combined manually.
3. On an empty profile, choose **Set up vault → Restore from an encrypted backup → Choose backup**. Select the .vf4 file, enter your reviewer name and the backup passphrase twice, then **Restore vault**. The backup passphrase becomes the restored vault password.
4. Verify workspace counts, archived items, one attachment and a finding history. Retain the original until the recovery is verified.

| Installation | Default vault |
|---|---|
| Windows setup or portable | `%LOCALAPPDATA%\VAPTForge\private\forge.vf4` |
| Linux packages | `~/.local/share/vaptforge/private/forge.vf4` or the configured XDG data directory. Check with `vaptforge --data-path` for installed commands. |
| Source checkout | `private/forge.vf4` under the working directory |

**Upgrading from v3** — Stop v3 and preserve an untouched backup. Before first v5 setup, place a copy named `forge.sqlite3` in the destination private directory. Opt into migration when prompted. Verify counts and a sample record. The old SQLite copy stays unencrypted. Protect it separately.

**Remove the program** — Stop the service first. Use Windows Installed apps for setup, delete the extracted portable program folder or AppImage, run `sudo apt remove vaptforge` for DEB, or run `bash uninstall.sh` for a script installation. These actions preserve the vault. Under **Settings → Manage workspaces**, archive a workspace to hide it, restore it to resume work or delete an archived workspace permanently. Deleting a workspace does not remove separate backups.

## Troubleshooting

| Symptom | Next step |
|---|---|
| Browser did not open | Keep the launcher running and open http://127.0.0.1:8765 manually. Check the terminal for startup errors. |
| Session changed or edits are stale | Close extra tabs, unlock again and refresh the workspace before reapplying unsaved changes. |
| AppImage fails to mount | Use the extraction command under Installation. Check available disk space and execution permissions. |
| Script cannot locate the package | Put the original DEB beside install.sh with its exact filename. Run as the same regular user. |
| Fewer findings than rows | Check Assets, recurring records, merged items and active filters. Choose Reset in Findings. |
| Add image is disabled | In Evidence, change All evidence to a specific linked finding. |
| Cannot save a decision | Check the required note, severity, impact, justification and owner. Retesting requires dated fresh evidence. |
| No eligible findings | Review the approval, decision, audience and filters. Keep uncertain items under review. |
| Upload rejected | Keep imports and images at or below 5 MB each and images at or below 16 megapixels. Use a supported format. |
| Can't unlock | Verify which vault and passphrase you are using. Restore a known backup in an empty profile. Use Forgot passphrase if a recovery key was set up. |

Allow up to 10,000 records per workspace and 64 MB per vault before encryption, including encoded images. Review retention dates manually. Keep exports, backups and source reports outside public repositories.

## Source and verification

For contributors, use Python 3.12 or 3.13 from the repository root. Create a virtual environment with `python -m venv .venv`. Activate it using `source .venv/bin/activate` on Linux or `.\.venv\Scripts\Activate.ps1` in PowerShell.

```bash
python -m pip install -r requirements.txt httpx
python -m unittest discover -s tests -v
python tools/check_download.py
python -m vaptforge serve --open
```

The compiled interface is included. To rebuild it, run `npm --prefix frontend ci`, then `npm --prefix frontend run build`. Legacy CLI commands use separate unencrypted SQLite storage. For Linux package checks, see the build notes below.

**Test scope** — 46 application tests passed. Linux checks covered extracted DEB launch, AppImage extraction mode, user installation and removal, vault reuse and report export on Debian. Native Windows and privileged DEB installation, FUSE mounting, Kali and Ubuntu need separate confirmation.

[Windows guide](docs/windows.md) · [Linux guide](docs/linux.md) · [Windows build](docs/build-windows.md) · [Linux build](docs/linux-build.md) · [Data design and verification](docs/verification.md) · [Case generator](tools/cases.py) · [Windows verifier for signed releases](windows/Verify-Update.ps1)

**Mohammad Danish** · [GitHub](https://github.com/mrdaynish) · [LinkedIn](https://www.linkedin.com/in/mrdaynish) · [MIT license](LICENSE)

Copyright © 2026 Mohammad Danish. Bundled third-party components retain their own terms.
