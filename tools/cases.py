"""Generate a fictional portfolio in isolation. Never opens the user's vault."""

from pathlib import Path
from datetime import date, timedelta
from tempfile import TemporaryDirectory
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vaptforge import assessment as a
from vaptforge.delivery import export
from vaptforge.vault import Vault

DATA = [
    (
        "Student portal",
        "Web application",
        "Placement portal, draft answers and decisions. Only fictional student and coordinator roles.",
        "A placement coordinator could change answers attributed to a student. Prioritize role boundaries before the next placement cycle. Two correctly denied or permitted controls remain in inventory.",
        [
            (
                "Coordinator can edit student answers",
                "Placement portal",
                "High",
                "Registrar apps",
                "The submitted role matrix records an allowed edit where the expected decision was deny. Both denial and success appear with HTTP 200 in separate controls.",
                "Student submissions could lose integrity and disputes could involve the wrong author.",
                "Separate approval permissions from answer editing and add a role regression check.",
                "A confirmed integrity impact crosses account ownership boundaries. No confidentiality loss was established.",
                "Confirmed",
                "CWE-284",
            ),
            (
                "Draft previews in support logs",
                "Support console",
                "Medium",
                "Platform",
                "The fictional log review includes a full draft preview attached to a support case.",
                "Support personnel can read text beyond the needs of the case.",
                "Limit event records to a reference and event status.",
                "The audience is restricted to the support team.",
                "In progress",
                "CWE-532",
            ),
            (
                "Expired session retained",
                "Placement portal",
                "Medium",
                "Registrar apps",
                "The supplied expiry review shows a session active beyond the agreed timeout.",
                "A shared workstation may keep a prior session active.",
                "Enforce the approved server-side timeout.",
                "Shared use increases exposure but requires access to the same device.",
                "Ready for retest",
                "CWE-613",
            ),
            (
                "Verbose error screen",
                "Notification center",
                "Low",
                "Platform",
                "A synthetic error page displayed an internal queue name.",
                "The user sees internal system details.",
                "Use a reference number and keep diagnostics private.",
                "No student records or credentials appeared.",
                "Resolved",
                "CWE-209",
            ),
        ],
    ),
    (
        "Branch controls",
        "Network",
        "Synthetic branch configuration extracts, device inventory and governance records.",
        "A retired transport policy remains assigned to a branch service. A second review found a gap in log retention. Inventory alone was not treated as evidence of either condition.",
        [
            (
                "Transport policy exception expired",
                "Branch gateway",
                "High",
                "Infrastructure",
                "Configuration review CR-17 documents an expired exception for unencrypted business records.",
                "Records in transit may be exposed outside their intended trust boundary.",
                "Apply the approved encrypted transport profile and retire the old exception.",
                "Sensitive records are involved and the compensating control has expired.",
                "In progress",
                "CWE-319",
            ),
            (
                "Audit retention below policy",
                "Log collector",
                "Low",
                "Operations",
                "The configuration extract retains seven days. The fictional policy requires thirty.",
                "Delayed incident reviews may lack activity evidence.",
                "Set retention to thirty days and verify capacity.",
                "Central archives reduce immediate impact.",
                "Confirmed",
                "Governance",
            ),
        ],
    ),
    (
        "Retest verification",
        "Retest",
        "Synthetic follow-up records for a support log correction.",
        "The first change excluded the primary log but missed the secondary export. The team reopened the item. A second comparison covered both destinations and supported closure.",
        [
            (
                "Case notes copied to operational logs",
                "Support portal",
                "Medium",
                "Application team",
                "The initial review found private case comments in both the primary log and support export.",
                "Staff outside the case team could see private comments.",
                "Remove case text from both output paths and use an event identifier.",
                "Access was limited to internal teams.",
                "Resolved",
                "CWE-532",
            )
        ],
    ),
]


def build(i):
    name, typ, scope, summary, rows = DATA[i]
    p = a.project(name, scope)
    who = "Mohammad Danish"
    day = date.today()

    def change(action, **values):
        return a.change(p, action, values, who)

    change(
        "profile",
        scope=scope,
        type=typ,
        assessor=who,
        client="Northlake University · Fictional",
        classification="Illustrative",
        company="VAPTForge Labs",
        version="1.0",
        start=str(day - timedelta(days=7)),
        end=str(day),
        summary=summary,
        method="Compare supplied evidence with agreed policy and record exceptions for the responsible team.",
        exclusions="Production systems, personal records and third-party services.",
        limitations="Training scenario. All records are fictional. No live testing or client engagement was performed.",
        audience="Service owners",
    )
    for j, (
        title,
        asset,
        sev,
        owner,
        evidence,
        impact,
        remedy,
        rationale,
        state,
        cwe,
    ) in enumerate(rows):
        change(
            "edit",
            title=title,
            asset=asset,
            severity=sev,
            business=sev,
            owner=owner,
            evidence=evidence,
            proof=evidence,
            impact=impact,
            remedy=remedy,
            rationale=rationale,
            status="Confirmed",
            category=["Web controls", "Configuration", "Data handling"][i],
            approved="Yes",
            due=str(day + timedelta(days=j * 5 - 2)),
            cwe=cwe,
            note="Compared with the documented control.",
        )
        r = p["records"][-1]
        change("asset", name=asset, criticality=sev, owner=owner, boundary="In scope")

        def move(s, note, **kwargs):
            change("edit", id=r["id"], status=s, note=note, **kwargs)

        if state != "Confirmed":
            move("In progress", "Assigned correction to the service owner.")
        if state in ["Ready for retest", "Resolved"]:
            move(
                "Ready for retest",
                "Change record received. Verify using comparable evidence.",
            )
        if i == 2:
            move(
                "Reopened",
                "Secondary export still contains case comments.",
                retestDate=str(day),
                performed="Removed notes in the primary logger.",
                after="Primary log shows only an event ID. Secondary export still includes the comment.",
            )
            move("In progress", "Include the secondary export in remediation.")
            move(
                "Ready for retest",
                "The team supplied comparison records for both destinations.",
            )
        if state == "Resolved":
            move(
                "Resolved",
                "Both samples meet the documented requirements.",
                retestDate=str(day),
                performed=remedy,
                after=(
                    "Matched primary and secondary samples now contain only event references."
                    if i == 2
                    else "Both example error screens display a support reference only."
                ),
            )
    if not i:
        for j, t in enumerate(
            [
                "Decision notification delayed",
                "Attachment retention unclear",
                "Profile change pending review",
            ]
        ):
            change(
                "edit",
                title=t,
                asset="Placement portal",
                evidence="Follow-up required. The supplied record is incomplete.",
                status="Under review" if j == 1 else "Open",
            )
        for user in ("Student A", "Student B"):
            a.add(
                p,
                "Read draft · Matches",
                user,
                "Policy and recorded behavior agree.",
                "AccessMatrix",
                "Inventory",
            )
    if i == 1:
        a.add(
            p,
            "Host inventory",
            "Branch gateway",
            "Device ownership confirmed in the asset register.",
            "Nmap",
            "Inventory",
        )
    for n, t in enumerate([t for g in a.GROUPS.values() for t in g]):
        if n < 7 or i == 2:
            change(
                "check",
                name=t,
                state="Completed" if n < 3 or n > 6 or i == 1 else "Not applicable",
                note=(
                    "Compared with the fictional assessment brief."
                    if n < 3 or n > 6 or i == 1
                    else "Network review outside this brief."
                ),
            )
    return p


if __name__ == "__main__":
    out = ROOT / "case-studies"
    with TemporaryDirectory() as tmp:
        v = Vault(Path(tmp) / "training.vf4")
        v.open("Training-only-4!", True)
        for i, slug in enumerate(["01-portal", "02-branch", "03-retest"]):
            p = build(i)
            if i == 0:
                (out / "05-executive.pdf").write_bytes(export(p, "Executive", "pdf"))
            v.data["projects"][p["name"]] = p
            for fmt in ("pdf", "docx", "html"):
                (out / (slug + "." + fmt)).write_bytes(
                    export(
                        p,
                        "Retest" if i == 2 else "Client",
                        fmt,
                        ["Indigo", "Marine", "Graphite"][i],
                    )
                )
            (out / (slug + "-portfolio.json")).write_bytes(
                export(p, "Portfolio", "json")
            )
        v.commit(v.data)
        (out / "training.vf4").write_bytes(v.path.read_bytes())
