import React, { useState } from "react";
import { ShieldCheck, Download, ArrowRight, GitCompare } from "lucide-react";
import { code } from "./Kit";

export function Coverage({ p }) {
  return (
    <div className="vfGrid">
      {p.coverage.map((c) => (
        <section className="box vfCard" key={c.group}>
          <strong>{c.group}</strong>
          <progress aria-label={c.group} value={c.done} max={c.total || 1} />
          <span>
            {c.done} of {c.total} applicable · {c.blocked} blocked ·{" "}
            {c.excluded} excluded
          </span>
          {!!c.missing.length && (
            <details>
              <summary>{c.missing.length} missing evidence links</summary>
              {c.missing.map((n) => (
                <p key={n}>{n}</p>
              ))}
            </details>
          )}
        </section>
      ))}
    </div>
  );
}

export function Insights({ p, open, go, save }) {
  const s = p.analytics;
  const [limit, setLimit] = useState(10);
  const exact = p.records.filter((r) => r.possible && !r.merged).length;
  return (
    <>
      <div className="sectionHeading">
        <div>
          <h2>Remediation overview</h2>
          <p>Active findings only, excluding merged records.</p>
        </div>
        <button onClick={() => go("Findings", { group: "Overdue" })}>
          Review overdue <ArrowRight />
        </button>
      </div>
      <div className="vfGrid vfStats">
        {Object.entries({
          Active: s.active,
          "High or critical": s.high,
          "Past due": s.late,
          "No owner": s.unassigned,
          "No deadline": s.undated,
          "Risk reviews overdue": s.reviews,
        }).map(([label, value]) => (
          <section className="box vfCard" key={label}>
            <small>{label}</small>
            <strong className="vfNumber">{value}</strong>
          </section>
        ))}
      </div>
      <section className="box vfCard">
        <h3>Days since first observation</h3>
        {Object.entries(s.ages).map(([k, n]) => (
          <div className="vfBar" key={k}>
            <span>{k}</span>
            <progress aria-label={k + " days"} value={n} max={s.active || 1} />
            <strong>{n}</strong>
          </div>
        ))}
      </section>
      <section className="box vfCard">
        <h3>Work by owner</h3>
        {!s.owners.length && <p>No active findings.</p>}
        {s.owners.slice(0, limit).map((o) => (
          <button
            key={o.owner}
            className="vfOwner"
            onClick={() =>
              go("Findings", {
                group: "Active",
                owner: o.owner === "Unassigned" ? "" : o.owner,
                unowned: o.owner === "Unassigned",
              })
            }
          >
            <strong>{o.owner}</strong>
            <span>
              {o.active} active · {o.high} high or critical · {o.late} overdue
            </span>
            <ArrowRight />
          </button>
        ))}
        {s.owners.length > limit && (
          <button onClick={() => setLimit(limit + 20)}>More owners</button>
        )}
      </section>
      <section className="box vfCard">
        <h3>Duplicate review</h3>
        <button onClick={() => go("Findings", { group: "Duplicates" })}>
          {exact + " pending title matches"} <ArrowRight />
        </button>
        {!!exact && (
          <button onClick={() => save("rebuildMatches", {})}>
            Clear outdated matches
          </button>
        )}
        <p>
          {p.related.length} additional suggestions by CVE or similar title.
          Check both records before merging.
        </p>
        {p.related.slice(0, limit).map((m) => (
          <div className="vfCompare" key={m.id}>
            <small>{m.reason}</small>
            {[m.primary, m.id].map((id) => (
              <button
                key={id}
                onClick={() => open("finding", p.records[id - 1])}
              >
                {code(id)} · {p.records[id - 1].title}
              </button>
            ))}
            <button onClick={() => open("compare", m)}>
              <GitCompare /> Compare records
            </button>
          </div>
        ))}
        {p.related.length > limit && (
          <button onClick={() => setLimit(limit + 20)}>More suggestions</button>
        )}
      </section>
    </>
  );
}

export function Integrity({ call, revision, downloadFile }) {
  const [report, setReport] = useState(null),
    [running, setRunning] = useState(false),
    [error, setError] = useState("");
  async function verify() {
    setRunning(true);
    setError("");
    setReport(null);
    try {
      setReport(await call("verify"));
    } catch (e) {
      setError(e.message);
    } finally {
      setRunning(false);
    }
  }
  return (
    <section className="box vfCard">
      <h2>Evidence integrity</h2>
      <p>
        Compare saved attachments with their SHA-256 hashes and check the
        activity chain in this workspace. Keep a manifest separately to compare
        snapshots.
      </p>
      <button className="primary" disabled={running} onClick={verify}>
        <ShieldCheck />
        {running ? "Checking…" : "Verify workspace"}
      </button>
      {error && <p role="alert">{error}</p>}
      {report && report.revision === revision && (
        <>
          <h3 aria-live="polite">
            {report.ok ? "Checks passed" : "Review required"}
          </h3>
          <p>
            Revision {report.revision} · {report.entries} events ·{" "}
            {report.files.length} attachments · {report.records.length} records
          </p>
          {report.baselinePending ? (
            <p>
              Legacy history is unverified until the first new activity
              establishes a baseline.
            </p>
          ) : (
            <p>
              {report.legacy} earlier events were included at migration. Local
              checks cannot prove authorship or detect a restored older vault.
            </p>
          )}
          {report.errors.map((e) => (
            <strong key={e}>{e}</strong>
          ))}
          <small>Computed activity digest</small>
          <code>{report.head}</code>
          <button
            onClick={() =>
              downloadFile(
                new Blob([JSON.stringify(report, null, 2)], {
                  type: "application/json",
                }),
                "VAPTForge-integrity-" + revision + ".json",
              )
            }
          >
            <Download /> Download manifest
          </button>
        </>
      )}
    </section>
  );
}
