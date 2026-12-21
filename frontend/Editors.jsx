import React, { useState } from "react";
import { Rules, useDraft, Pair, Save, code, date, today, Select } from "./Kit";
import {
  Check,
  ShieldCheck,
  ArrowRight,
  BookOpen,
  FileDown,
  Calculator,
} from "lucide-react";
export function Editor({ kind, seed = {}, p, save, busy }) {
  const defaults = {
    create: {
      type: "Web application",
      classification: "Confidential",
      version: "1.0",
    },
    asset: { criticality: "Unrated", boundary: "In scope" },
    check: { state: "Pending" },
    settings: { minutes: "15" },
  };
  const { f, d, submit } = useDraft({ ...defaults[kind], ...seed });
  const title = {
    profile: "Engagement details",
    create: "New engagement",
    asset: "Asset details",
    check: "Coverage record",
    template: "New template", advisory:"Review advisory", compare:"Compare findings", revoke:"Disable recovery",
    settings: "Vault preferences",
    backup: "Encrypted backup",
    delete: "Delete archived workspace",
  }[kind];
  const profile = ["create", "profile"].includes(kind);
  return (
    <form noValidate onSubmit={submit((v) => save(kind, kind==="compare"?{...v,merge:v.choice==="Merge into primary"}:v))}>
      <h2>{title}</h2>
      {kind==="revoke"&&<><p>This removes the current recovery key for this vault. If you forget the passphrase you will need a separate backup.</p>{f("current","Current passphrase","password",true)}</>}
      {kind==="advisory"&&<><h3>{seed.code} · {code(seed.id)}</h3>{f("verdict","Applicability",["Needs review","Applicable","Not applicable"])}{f("note","Review reason (8+ characters)","area",true)}</>}
      {kind==="compare"&&<>{[seed.primary,seed.id].map(id=><section key={id} className="box vfCard"><strong>{id===seed.primary?"Primary":"Candidate"} · {code(id)} · {p.records[id-1].title}</strong><span>{p.records[id-1].asset}</span><pre>{p.records[id-1].evidence}</pre></section>)}
      <p>Merging retires the candidate from active totals and keeps its original evidence. This cannot be undone in the interface.</p>
      {f("choice","Decision",["Keep separate","Merge into primary"],true)}{f("note","Review reason (8+ characters)","area",true)}</>}
      {profile && (
        <>
          {kind === "create" && f("name", "Workspace name", "", true)}
          <Pair>
            {f("client", "Client")}
            {f("assessor", "Lead assessor")}
          </Pair>
          <Pair>
            {f("type", "Assessment type", [
              "Web application",
              "API",
              "Network",
              "Mobile",
              "Cloud configuration",
              "Retest",
              "Other",
            ])}
            {f("classification", "Classification", [
              "Confidential",
              "Restricted",
              "Internal",
              "Public",
            ])}
          </Pair>
          {f(
            "scope",
            "Assessment scope",
            "area",
            true,
            "Authorized systems and boundaries",
          )}
          <details open={kind === "profile"}>
            <summary>Dates, exclusions and report branding</summary>
            <Pair>
              {f("start", "Start date", "date")}
              {f("end", "End date", "date")}
            </Pair>
            {f("authorization", "Authorization reference")}
            {f("exclusions", "Excluded assets", "area")}
            {f("limitations", "Limitations", "area")}
            {f("method", "Methodology", "area")}
            <Pair>
              {f("company", "Company name")}
              {f("version", "Document version")}
            </Pair>
            {f("audience", "Report audience")}
            {f("summary", "Executive summary", "area")}
            {f("retention", "Data retention review", "date")}
          </details>
        </>
      )}
      {kind === "asset" && (
        <>
          {seed.name ? <h3>{seed.name}</h3> : f("name", "Asset name", "", true)}
          {f("owner", "Responsible team")}
          <Pair>
            {f("criticality", "Criticality", [
              "Unrated",
              "Low",
              "Medium",
              "High",
              "Critical",
            ])}
            {f("boundary", "Boundary", [
              "In scope",
              "Excluded",
              "Pending confirmation",
            ])}
          </Pair>
          {f("notes", "Notes", "area")}
        </>
      )}
      {kind === "check" && (
        <>
          {seed.name ? (
            <h3>{seed.name}</h3>
          ) : (
            f("name", "Custom assessment item", "", true)
          )}
          {f("state", "Coverage", [
            "Pending",
            "Completed",
            "Blocked",
            "Not applicable",
          ])}
          <Pair>{f("owner","Owner")}{f("due","Deadline","date")}</Pair>
          {f("recordId","Linked finding number")}
          {f("reference", "Evidence reference")}
          {f("note", "Outcome or reason", "area", d.state !== "Pending")}
        </>
      )}
      {kind === "template" && (
        <>
          {f("title", "Template title", "", true)}
          <Pair>
            {f("category", "Category")}
            {f("cwe", "CWE / OWASP")}
          </Pair>
          {f("description", "Description", "area")}
          {f("impact", "Business impact", "area")}
          {f("remedy", "Recommendation", "area", true)}
          {f("guidance", "Severity guidance")}
          {f("reference", "Reference")}
        </>
      )}
      {kind === "backup" && (
        <>
          <p>
            Includes every engagement, archived data and evidence. Use a separate passphrase. Restore into an empty vault using this password.
          </p>
          {f("password", "Backup passphrase", "password", true)}
          <Rules value={d.password}/>
          {f("confirm", "Confirm passphrase", "password", true)}
        </>
      )}
      {kind === "settings" &&
        f("minutes", "Auto-lock after inactivity (minutes)", [
          "5",
          "15",
          "30",
          "60",
        ])}
      {kind === "delete" && (
        <>
          <p>
            This removes the workspace, its history and images from this vault.
            Existing backups are unaffected. Type <b>{seed.project}</b> to
            confirm.
          </p>
          {f("confirm", "Workspace name", "", true)}
        </>
      )}
      <Save busy={busy}>
        {kind === "create"
          ? "Create workspace"
          : kind === "delete"
            ? "Delete permanently"
            : kind === "backup"
              ? "Download backup"
              : "Save changes"}
      </Save>
    </form>
  );
}

const versionMetrics = {
  3.1: {
    AV: "NALP",
    AC: "LH",
    PR: "NLH",
    UI: "NR",
    S: "UC",
    C: "NLH",
    I: "NLH",
    A: "NLH",
  },
  "4.0": {
    AV: "NALP",
    AC: "LH",
    AT: "NP",
    PR: "NLH",
    UI: "NPA",
    VC: "NLH",
    VI: "NLH",
    VA: "NLH",
    SC: "NLH",
    SI: "NLH",
    SA: "NLH",
  },
};
const metricNames = {
  AV: "Attack vector",
  AC: "Complexity",
  PR: "Privileges",
  UI: "User interaction",
  S: "Scope",
  C: "Confidentiality",
  I: "Integrity",
  A: "Availability",
  AT: "Requirements",
  VC: "System confidentiality",
  VI: "System integrity",
  VA: "System availability",
  SC: "Subsequent confidentiality",
  SI: "Subsequent integrity",
  SA: "Subsequent availability",
};
function optionLabel(metric, code) {
  const names = {
    AV: { N: "Network", A: "Adjacent", L: "Local", P: "Physical" },
    UI: { N: "None", R: "Required", P: "Passive", A: "Active" },
    AT: { N: "None", P: "Present" },
    S: { U: "Unchanged", C: "Changed" },
  };
  return (
    code + " · " + (names[metric] || { N: "None", L: "Low", H: "High" })[code]
  );
}
function CalculatorPanel({ d, set, call }) {
  const [version, versionSet] = useState(
      d.vector?.startsWith("CVSS:4") ? "4.0" : "3.1",
    ),
    [values, put] = useState({}),
    [score, show] = useState(d.score),
    [err, error] = useState("");
  async function calc(v) {
    try {
      const x = await call("score", { vector: v });
      show(x.score);
      set("vector", v);
      error("");
      if (d.severity === "Unrated" && x.score != null)
        set(
          "severity",
          x.score >= 9
            ? "Critical"
            : x.score >= 7
              ? "High"
              : x.score >= 4
                ? "Medium"
                : x.score
                  ? "Low"
                  : "Info",
        );
    } catch (e) {
      error(e.message);
    }
  }
  const metrics = versionMetrics[version];
  return (
    <div className="calc">
      <h3>
        <Calculator />
        CVSS {score != null && <span className="pill">{score}</span>}
      </h3>
      <div className="row">
        <input
          name="vector"
          aria-label="CVSS vector"
          value={d.vector || ""}
          placeholder="CVSS:3.1/… or CVSS:4.0/…"
          onChange={(e) => {
            set("vector", e.target.value);
            show(null);
          }}
        />
        <button type="button" onClick={() => calc(d.vector || "")}>
          Calculate
        </button>
      </div>
      <details>
        <summary>Build a base vector</summary>
        <Select
          label="Version"
          value={version}
          items={Object.keys(versionMetrics)}
          set={(s) => {
            versionSet(s);
            put({});
          }}
        />
        <div className="pair">
          {Object.entries(metrics).map(([k, opts]) => (
            <div className="field" key={k}>
              {metricNames[k]} ({k})
              <Select
                label={k}
                value={values[k] ? optionLabel(k, values[k]) : "Select"}
                items={opts.split("").map((v) => optionLabel(k, v))}
                set={(v) => put({ ...values, [k]: v[0] })}
              />
            </div>
          ))}
        </div>
        <button
          type="button"
          disabled={Object.keys(values).length !== Object.keys(metrics).length}
          onClick={() =>
            calc(
              "CVSS:" +
                version +
                "/" +
                Object.keys(metrics)
                  .map((k) => k + ":" + values[k])
                  .join("/"),
            )
          }
        >
          Apply vector
        </button>
      </details>
      {err && <p className="fieldError">{err}</p>}
    </div>
  );
}
export function Finding({ seed = {}, p, save, auth, call, busy }) {
  const { d, f, set, submit } = useDraft({
    status: "Open",
    severity: "Unrated",
    kind: "Finding",
    business: "Unrated",
    approved: "No",
    ...seed,
  });
  const old = seed.status || "Open",
    retest =
      old === "Ready for retest" && ["Resolved", "Reopened"].includes(d.status);
  const [advanced, toggle] = useState(seed.showRisk || false);
  return (
    <form
      noValidate
      onSubmit={submit((values) => {
        let { history, advisories, sightings, showRisk, ...changes } = values;
        save("edit", changes);
      })}
    >
      <small className="eyebrow">
        {seed.id ? code(seed.id) + "  ·  " + seed.source : "Evidence review"}
      </small>
      <h2>{seed.id ? "Review finding" : "New finding"}</h2>
      {seed.id && (
        <details open>
          <summary>Original evidence</summary>
          <pre>{seed.evidence}</pre>
          {seed.sightings.map((s, i) => (
            <p key={i}>
              {s.filename} · {date(s.at)}
              <br />
              {s.hash}
            </p>
          ))}
          {p.records
            .filter((r) => r.merged === seed.id)
            .map((r) => (
              <pre key={r.id}>
                Merged {code(r.id)} · {r.evidence}
              </pre>
            ))}
        </details>
      )}
      {f("title", "Title", "", true)}
      <Pair>
        {f("asset", "Affected asset", "", true)}
        {f("kind", "Record type", ["Finding", "Inventory"])}
      </Pair>
      {p.assets[d.asset]?.boundary === "Excluded" && (
        <p className="fieldError">
          Excluded asset. Check the engagement scope.
        </p>
      )}
      {!seed.id && f("evidence", "Original evidence", "area", true)}
      <Pair>
        {f("status", "Decision", [old, ...(auth.flow[old] || [])])}
        {f("severity", "Technical severity", auth.levels)}
      </Pair>
      {seed.guidance && <p>{seed.guidance}</p>}
      {f("impact", "Business impact", "area", auth.active.includes(d.status))}
      {f(
        "rationale",
        "Severity justification",
        "",
        auth.active.includes(d.status),
      )}
      <details open={advanced} onToggle={(e) => toggle(e.currentTarget.open)}>
        <summary>Risk, CVSS and classification</summary>
        <Pair>
          {f("category", "Category")}
          {f("cwe", "CWE / OWASP reference")}
        </Pair>
        {f("description", "Description", "area")}
        {f("reference", "Reference")}
        <Pair>
          {f("business", "Business risk", [
            "Unrated",
            "Low",
            "Medium",
            "High",
            "Critical",
          ])}
          <div className="field">
            Asset criticality
            <b>{p.assets[d.asset]?.criticality || "Unrated"}</b>
          </div>
        </Pair>
        <CalculatorPanel d={d} set={set} call={call} />
      </details>
      <Pair>
        {f("owner", "Remediation owner")}
        {f(
          "due",
          d.status === "Risk accepted" ? "Acceptance review date" : "Due date",
          "date",
        )}
      </Pair>
      {f("remedy", "Remediation", "area")}
      {d.status === "Risk accepted" &&
        f("approval", "Approver and approval reference", "", true)}
      {retest && (
        <div className="calc">
          <h3>Retest evidence</h3>
          {f("retestDate", "Retest date", "date", true)}
          {f("performed", "Change implemented", "area", true)}
          {f("after", "Updated evidence", "area", true)}
        </div>
      )}
      {seed.id &&
        f(
          "note",
          "Review note",
          "area",
          true,
          "Explain your decision and supporting evidence.",
        )}
      {f(
        "proof",
        "Client-safe evidence summary",
        "area",
        false,
        "Use only reviewed text. Raw evidence stays internal.",
      )}
      {f("approved", "Approved for external reports", ["No", "Yes"])}
      {d.approved === "Yes" && (
        <p>Review all fields for confidential details before exporting.</p>
      )}
      <div className="stickySave">
        <Save busy={busy}>{seed.id ? "Save review" : "Save finding"}</Save>
      </div>
      {seed.id && (
        <>
          <h3>Decision history</h3>
          {[...seed.history].reverse().map((h, i) => (
            <div className="trail" key={i}>
              <b>
                {h.status} · {h.actor || "Legacy reviewer"}
              </b>
              <small>{date(h.at || h.created)}</small>
              <p>{h.note}</p>
              {h.after && (
                <pre>
                  {h.performed} · {h.after}
                </pre>
              )}
            </div>
          ))}
        </>
      )}
    </form>
  );
}
