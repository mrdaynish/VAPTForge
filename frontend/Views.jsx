import React, { useEffect, useState } from "react";
import {
  SlidersHorizontal,
  ArrowUpRight,
  Layers,
  Clock,
  ShieldAlert,
  CheckCircle2,
  ChevronRight,
  Activity,
  FileDown,
  ListChecks,
  ChartPie,
  Plus,
  ArrowRight,
  Trash2,
  Camera,
  Flag,
  FolderOpen,
  ShieldCheck,
  Lock,
  Database,
  Download,
  Check,
  BookOpen,
  CalendarDays,
  RefreshCw,
  Search,
  Archive,
  FileImage,
  ClipboardList,
} from "lucide-react";
import { code, date, today, Select, Pair, Drop } from "./Kit";
export const hues = {
  Critical: "#ff7594",
  High: "#ffac67",
  Medium: "#ffda80",
  Low: "#84baff",
  Info: "#52dcba",
  Unrated: "#9288c1",
};
import {Insights,Integrity,Coverage} from "./Review";
const searchText = new WeakMap();
function searchable(r){
  if(!searchText.has(r)) searchText.set(r,(code(r.id)+" "+JSON.stringify(r)).toLowerCase());
  return searchText.get(r)
}
export const current = (p) =>
  p.records.filter((r) => !r.merged && r.kind === "Finding");
export const late = (r) =>
  r.due &&
  r.due < today() &&
  !["Resolved", "False positive"].includes(r.status);
const count = (rows, k, v) => rows.filter((r) => r[k] === v).length;
const items = (p) => Object.values(p.assets);
export function groups(p, auth) {
  const extra = Object.keys(p.checks).filter(
    (t) => !Object.values(auth.groups).flat().includes(t),
  );
  return extra.length ? { ...auth.groups, "Custom items": extra } : auth.groups;
}
export function Summary({ title, children, action, click }) {
  return (
    <div className="sectionHeading">
      <div>
        <h2>{title}</h2>
        {children}
      </div>
      {action && (
        <button onClick={click}>
          <Plus />
          {action}
        </button>
      )}
    </div>
  );
}
function Badge({ r }) {
  return (
    <span className="pill" style={{ color: hues[r.severity] }}>
      {r.severity}
    </span>
  );
}
function Status({ value }) {
  return (
    <span
      className="pill"
      style={{
        color: {
          Resolved: "#56dabb",
          Confirmed: "#c7acff",
          "In progress": "#84bdff",
          "Ready for retest": "#ffcb7e",
          Reopened: "#ff879d",
        }[value],
      }}
    >
      {value}
    </span>
  );
}
export function Table({
  rows,
  open,
  empty = "No matching findings",
  limit = 50,
}) {
  const [n, more] = useState(limit);
  return (
    <>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {["Finding", "Severity", "Decision", "Owner", "Due date", ""].map(
                (t) => (
                  <th key={t}>{t}</th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, n).map((r) => (
              <tr key={r.id} onClick={() => open("finding", r)}>
                <td>
                  <button>
                    <span className="id">{code(r.id)}</span> {r.title}
                  </button>
                  <small>{r.asset}</small>
                </td>
                <td>
                  <Badge r={r} />
                </td>
                <td>
                  <Status value={r.status} />
                </td>
                <td>{r.owner || "Unassigned"}</td>
                <td className={late(r) ? "late" : ""}>{late(r) && <span className="overdue">Overdue </span>}{r.due || "—"}</td>
                <td>
                  <ChevronRight size={16} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && <div className="none">{empty}</div>}
      {n < rows.length && (
        <button onClick={() => more(n + 50)}>Show more</button>
      )}
    </>
  );
}
function Bars({ rows, by }) {
  const group = new Map();
  rows.forEach((r) =>
    group.set(
      r[by] || "Unclassified",
      (group.get(r[by] || "Unclassified") || 0) + 1,
    ),
  );
  return [...group]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([label, n], i) => (
      <div className="track" key={label}>
        <div>
          {label}
          <b>{n}</b>
        </div>
        <div>
          <i
            style={{
              width: (100 * n) / rows.length + "%",
              background: [
                "#a28aff",
                "#6db9fa",
                "#50d7b8",
                "#f7bb78",
                "#fb8298",
              ][i],
            }}
          />
        </div>
      </div>
    ));
}
export function Home({ p, auth, go, open }) {
  const rows = current(p),
    active = rows.filter((r) => auth.active.includes(r.status)),
    due = rows.filter(late),
    done = count(rows, "status", "Resolved");
  const all = Object.values(groups(p, auth)).flat(),
    needed = all.filter((t) => p.checks[t]?.state !== "Not applicable"),
    covered = needed.filter((t) => p.checks[t]?.state === "Completed").length;
  const pct = needed.length ? Math.round((100 * covered) / needed.length) : 0;
  const levels = [...auth.levels]
    .reverse()
    .filter((l) => l !== "Unrated" || active.some((r) => r.severity === l));
  const [highlight, hover] = useState(null);
  const selected = levels.includes(highlight) ? highlight : null;
  let offset = 0;
  const segments = levels.map(label => {
    const n = count(active, "severity", label);
    const length = active.length ? n*100/active.length : 0;
    const start = offset;
    offset += length;
    return {label,n,length,start};
  });
  const cards = [
    ["Findings", rows.length, Layers, {}],
    [
      "Awaiting review",
      rows.filter((r) => ["Open", "Under review"].includes(r.status)).length,
      Clock,
      { group: "Review queue" },
    ],
    ["Active risk", active.length, ShieldAlert, { group: "Active" }],
    ["Resolved", done, CheckCircle2, { status: "Resolved" }],
  ];
  const priority = [...active].sort(
    (a, b) =>
      Number(!!late(b)) - Number(!!late(a)) ||
      auth.levels.indexOf(b.severity) - auth.levels.indexOf(a.severity),
  );
  const [by, change] = useState("Status");
  const trend = Array.from({ length: 7 }, (_, i) => {
    const day = new Date(Date.now() - (6 - i) * 86400000)
      .toISOString()
      .slice(0, 10);
    return [
      day,
      rows.reduce(
        (s, r) =>
          s +
          r.history.filter(
            (h) =>
              (h.at || h.created)?.startsWith(day) &&
              h.status.toLowerCase() === "resolved",
          ).length,
        0,
      ),
    ];
  });
  if (!p.records.length)
    return (
      <section className="box start">
        <small className="eyebrow">Getting started</small>
        <h2>Start your assessment</h2>
        <p>Check the engagement boundaries, then import a report or add a finding by hand.</p>
        <div>{[
          [ClipboardList,"Review scope","Check dates, exclusions and authorization.",()=>go("Engagement")],
          [FolderOpen,"Import report","Bring in saved results from a file.",()=>open("import")],
          [Plus,"Add finding","Record a single observation with evidence.",()=>open("finding")]
        ].map(([Icon,label,hint,action])=><button key={label} aria-label={label} onClick={action}>
          <span className="tile"><Icon/></span><strong>{label}</strong><small>{hint}</small><ArrowRight/></button>)}</div>
      </section>
    );
  return (
    <>
      <section className="metrics">
        {cards.map(([name, n, Icon, filter]) => (
          <button
            key={name}
            className="box metric"
            onClick={() => go("Findings", filter)}
          >
            <span className="tile">
              <Icon />
            </span>
            <span>{name}</span>
            <strong>{n}</strong>
            <ArrowUpRight className="raise" />
          </button>
        ))}
      </section>
      <section className="charts">
        <div className="box">
          <h3>
            <ChartPie />
            Active severity
          </h3>
          <div className="distribution">
            <div className="donut">
              <svg viewBox="0 0 120 120" aria-hidden="true">
                <circle cx="60" cy="60" r="51" fill="none" stroke="#ffffff0d" strokeWidth="12"/>
                {segments.filter(s=>s.n).map(({label,length,start})=>
                  <circle key={label} cx="60" cy="60" r="51" pathLength="100"
                    fill="none" stroke={hues[label]} strokeWidth={label===selected?15:12}
                    opacity={!selected || selected===label?1:.32}
                    strokeDasharray={Math.max(length*.85,length-(length===100?0:1))+" 100"}
                    strokeDashoffset={-start} />)}
              </svg>
              <div><strong style={{color:hues[selected]}}>{selected?count(active,"severity",selected):active.length}</strong>
                <small>{selected || "Active"}</small></div>
            </div>
            <div className="legend">
              {levels.map((l) => (
                <button
                  key={l}
                  onPointerEnter={()=>hover(l)} onPointerLeave={()=>hover(null)}
                  onFocus={()=>hover(l)} onBlur={()=>hover(null)}
                  onClick={() =>
                    go("Findings", { group: "Active", severity: l })
                  }
                >
                  <i style={{ background: hues[l] }} />
                  {l}
                  <b>{count(active, "severity", l)}</b>
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="box queue">
          <h3>
            <Activity />
            Action queue
          </h3>
          {[
            [
              CalendarDays,
              "Past due",
              due.length,
              "Findings",
              { group: "Overdue" },
            ],
            [
              RefreshCw,
              "Ready for retest",
              count(rows, "status", "Ready for retest"),
              "Retesting",
            ],
            [
              Layers,
              "Possible duplicates",
              p.records.filter((r) => r.possible).length,
              "Findings",
              { group: "Duplicates" },
            ],
            [
              Flag,
              "Recurring records",
              rows.filter((r) => r.recurring).length,
              "Findings",
              { group: "Recurring" },
            ],
          ].map(([I, t, n, page, f]) => (
            <button className={n ? "attention" : "quiet"} key={t} onClick={() => go(page, f)}>
              <I />
              {t}
              <b>{n}</b>
              <ChevronRight />
            </button>
          ))}
        </div>
      </section>
      <div className="box table">
        <div className="tools">
          <h3>Priority findings</h3>
          <button onClick={() => go("Findings", { group: "Active" })}>
            View active <ArrowRight />
          </button>
        </div>
        <Table
          rows={priority.slice(0, 5)}
          open={open}
          empty="No active findings. Check the review queue for pending decisions."
        />
      </div>
      <div className="charts lower">
        <div className="box">
          <div className="sectionHeading">
            <h3>Active breakdown</h3>
            <Select
              label="Group by"
              value={by}
              items={["Status", "Asset", "Category"]}
              set={change}
            />
          </div>
          {active.length ? (
            <Bars rows={active} by={by.toLowerCase()} />
          ) : (
            <p>No active findings</p>
          )}
        </div>
        <div className="box">
          <h3>
            <ListChecks />
            Methodology coverage
          </h3>
          <button className="progress" onClick={() => go("Methodology")}>
            <strong>{pct}%</strong>
            {covered} of {needed.length} applicable checks <ChevronRight />
          </button>
          <div className="track">
            <div />
            <div>
              <i style={{ width: pct + "%" }} />
            </div>
          </div>
          <h3>Resolution updates · 7 days</h3>
          <div className="week">
            {trend.map(([day, n]) => (
              <div key={day}>
                <b>{n}</b>
                <i
                  style={{
                    height:
                      3 + (36 * n) / Math.max(1, ...trend.map((a) => a[1])),
                  }}
                />
                <small>{day.slice(5)}</small>
              </div>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}
export function filtered(p, auth, f) {
  return p.records.filter(
    (r) =>
      !r.merged &&
      (f.group === "Duplicates" ? r.possible : r.kind === "Finding") &&
      (!f.unowned || !r.owner) && (!f.group ||
        f.group === "All" ||
        f.group === "Duplicates" ||
        (f.group === "Active" && auth.active.includes(r.status)) ||
        (f.group === "Review queue" &&
          ["Open", "Under review"].includes(r.status)) ||
        (f.group === "Overdue" && late(r)) ||
        (f.group === "Recurring" && r.recurring)) &&
      ["severity", "status", "owner", "source"].every(
        (k) => !f[k] || f[k] === "All" || f[k] === r[k],
      ) &&
      (!f.q ||
        searchable(r)
          .includes(f.q.toLowerCase())),
  );
}
export function Findings({ p, auth, open, f, filter, go, save }) {
  const query=React.useDeferredValue(f.q);
  const rows = filtered(p, auth, {...f,q:query});
  const [expanded, expand] = useState(false);
  const applied = Object.entries(f).filter(([key,value])=> key!=="q" && value && value!=="All");
  const list = (k) => [
    "All",
    ...new Set(
      current(p)
        .map((r) => r[k])
        .filter(Boolean),
    ),
  ];
  return (
    <>
      <div className={"row filters"+(expanded?" expanded":"")}>
        <div className="search">
          <Search />
          <input
            aria-label="Search"
            value={f.q || ""}
            placeholder="Search ID, asset or evidence"
            onChange={(e) => filter({ ...f, q: e.target.value })}
          />
        </div>
        <button className="filterToggle" aria-expanded={expanded} onClick={()=>expand(!expanded)}>
          <SlidersHorizontal/>Filters{applied.length ? " ("+applied.length+")" : ""}
        </button>
        {Object.entries({
          group: [
            "All",
            "Active",
            "Review queue",
            "Overdue",
            "Duplicates",
            "Recurring",
          ],
          status: ["All", ...Object.keys(auth.flow)],
          severity: ["All", ...auth.levels],
          source: list("source"),
          owner: list("owner"),
        }).map(([k, opts]) => (
          <Select
            key={k}
            label={k}
            value={
              !f[k] || f[k] === "All" ? k[0].toUpperCase() + k.slice(1) : f[k]
            }
            items={opts}
            set={(v) => filter({ ...f, [k]: v })}
          />
        ))}
        <button className={!applied.length&&!f.q?"idleReset":""} onClick={() => filter({})}>Reset</button>
        {!!applied.length && <small className="activeFilters">{applied.map(([key,value])=>key+" · "+value).join("   /   ")}</small>}
      </div>
      {f.group === "Duplicates" ? (
        rows.length ? (
          rows.map((r) => (
            <section className="box slab" key={r.id}>
              <h3>
                {r.title} · {r.asset}
              </h3>
              <Pair>
                {[p.records[r.possible - 1], r].map((x) => (
                  <div key={x.id}>
                    <button onClick={() => open("finding", x)}>
                      {code(x.id)} · {x.status}
                    </button>
                    <pre>{x.evidence}</pre>
                  </div>
                ))}
              </Pair>
              <div className="row">
                <button
                  onClick={() => save("merge", { id: r.id, merge: false })}
                >
                  Keep separate
                </button>
                <button className="primary" onClick={() => open("merge", r)}>
                  Merge into {code(r.possible)}
                </button>
              </div>
            </section>
          ))
        ) : (
          <p>No pending comparisons.</p>
        )
      ) : (
        <div className="box table">
          <div className="tools">
            <h3>{rows.length} findings</h3>
            <button onClick={() => go("Reports", f)}>
              Export selection <FileDown />
            </button>
          </div>
          <Table rows={rows} open={open} />
        </div>
      )}
    </>
  );
}
export function Reports({ p, auth, f, download, busy }) {
  const [profile, choose] = useState("Client"),
    [style, setStyle] = useState("Indigo"),
    [fmt, format] = useState("PDF"),
    [images, include] = useState(false),
    [limited, limit] = useState(Object.keys(f).length > 0);
  const rows = (limited ? filtered(p, auth, f) : current(p)).filter(
    (r) => r.kind === "Finding",
  );
  const eligible = rows.filter(
    (r) =>
      profile === "Internal" ||
      (r.approved === "Yes" &&
        (profile === "Retest"
          ? ["Ready for retest", "Reopened", "Resolved"]
          : [...auth.active, "Resolved", "Risk accepted"]
        ).includes(r.status)),
  );
  const profiles = {
    Client: "Approved findings and recommended actions",
    Executive: "Business impact, priorities and ownership",
    Technical: "Technical context, vectors and rationale",
    Retest: "Fixes, verification notes and outcomes",
    Portfolio: "Anonymous IDs, severity and status only",
    Internal: "Private notes, evidence and review history",
  };
  return (
    <div className="reportLayout">
      <div className="box">
        <h3>Choose an audience</h3>
        <div className="profiles">
          {Object.entries(profiles).map(([k, t]) => (
            <button
              key={k}
              aria-pressed={profile===k}
              className={profile === k ? "selected" : ""}
              onClick={() => {
                choose(k);
                include(false);
              }}
            >
              <b>
                {k} {profile === k && <Check />}
              </b>
              <small>{t}</small>
            </button>
          ))}
        </div>
        <h4>File format</h4>
        <div className="row formats">
          {["PDF", "DOCX", "HTML", "JSON"].map((x) => (
            <button
              key={x}
              aria-pressed={x===fmt}
              className={x === fmt ? "selected" : ""}
              onClick={() => format(x)}
            >
              {x}
            </button>
          ))}
        </div>
        <Select
          label="Report theme"
          items={["Indigo", "Marine", "Graphite"]}
          value={style}
          set={setStyle}
        />
        {Object.keys(f).length > 0 && (
          <label className="tick">
            <input
              type="checkbox"
              checked={limited}
              onChange={(e) => limit(e.target.checked)}
            />
            Use Findings filters
          </label>
        )}
        {fmt !== "JSON" && !["Portfolio", "Executive"].includes(profile) && (
          <label className="tick">
            <input
              type="checkbox"
              checked={images}
              onChange={(e) => include(e.target.checked)}
            />
            Include all images linked to included findings
          </label>
        )}
        <p>
          {profile === "Internal"
            ? "Private. Internal JSON includes the full workspace history and records regardless of filters."
            : profile === "Portfolio"
              ? "Only approved findings are summarized. Check that counts can be disclosed."
              : "Review client details, methodology, scope and every approved field before sharing. Reports are unencrypted."}
        </p>
        <button
          disabled={busy || !eligible.length}
          className="primary"
          onClick={() =>
            download({
              profile,
              style,
              format: fmt.toLowerCase(),
              images: images && fmt !== "JSON",
              selection: limited ? rows.map((r) => r.id) : null,
            })
          }
        >
          <FileDown />
          Export {fmt}
        </button>
      </div>
      <div className="box">
        <small className="eyebrow">Content preview</small>
        <div key={profile+style} className={"paper " + style}>
          <b>
            {profile === "Portfolio" ? "VAPTForge" : p.company || "VAPTForge"} /{" "}
            {profile}
          </b>
          <h2>{profile === "Portfolio" ? "Anonymized assessment" : p.name}</h2>
          <p>
            {eligible.length} included · {rows.length - eligible.length}{" "}
            excluded
          </p>
          {eligible.slice(0, 8).map((r, i) => (
            <div key={r.id}>
              <b>{profile === "Portfolio" ? "Finding " + (i + 1) : r.title}</b>
              <small>
                {r.severity} · {r.status}
              </small>
            </div>
          ))}
          {!eligible.length && (
            <p>
              No eligible findings. Review a finding and approve it for external
              reports, or select Internal.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
function Picture({ file, call }) {
  const [url, update] = useState("");
  useEffect(() => {
    let live = true,
      u;
    call("image", { file }, true)
      .then((blob) => {
        if (live) {
          u = URL.createObjectURL(blob);
          update(u);
        }
      })
      .catch(() => update("error"));
    return () => {
      live = false;
      if (u) URL.revokeObjectURL(u);
    };
  }, [file]);
  return url === "error" ? (
    <p>Unable to verify or load this image.</p>
  ) : url ? (
    <a href={url} target="_blank" rel="noreferrer">
      <img src={url} alt="Saved evidence" />
    </a>
  ) : (
    <small>Checking image…</small>
  );
}
function Log({ p, open }) {
  const [q, find] = useState(""),
    [n, limit] = useState(40),
    [diff, compare] = useState([]);
  async function read(file) {
    try {
      const x = JSON.parse(await file.text()),
        old = x.workspace || x;
      if ((old.name || old.project) !== p.name || !Array.isArray(old.records))
        throw Error();
      const changes = p.records.flatMap((r) => {
        const prev = old.records.find(
          (a) => a.id === (old.project ? r.legacyId : r.id),
        );
        if (!prev) return [code(r.id) + " · New record"];
        const str = (a) =>
          [
            a.status,
            a.severity,
            a.owner || a.task?.owner,
            a.due || a.task?.due,
            a.history.length,
          ].join(" / ");
        return str(prev) === str(r)
          ? []
          : [code(r.id) + " · " + str(prev) + " → " + str(r)];
      });
      compare(
        changes.length
          ? changes
          : ["No changes to decisions, owners, deadlines or review counts."],
      );
    } catch {
      compare(["Choose a matching internal JSON snapshot."]);
    }
  }
  const events = [...p.log]
    .reverse()
    .filter((e) => JSON.stringify(e).toLowerCase().includes(q.toLowerCase()));
  return (
    <>
      <details className="box slab">
        <summary>Compare an earlier internal JSON export</summary>
        <Drop label="Earlier snapshot" set={read} accept=".json" />
        {diff.map((x, i) => (
          <p key={i}>{x}</p>
        ))}
      </details>
      <div className="box activityLog">
        <div className="activityFilter">
        <Search size={17} aria-hidden="true"/>
        <input
          aria-label="Search activity"
          placeholder="Filter activity"
          value={q}
          onChange={(e) => find(e.target.value)}
        />
        <small>{events.length} {events.length===1?"event":"events"}</small>
        </div>
        {!events.length && <p>No activity matches this filter.</p>}
        {events.slice(0, n).map((a, i) => (
          <details key={i + q}>
            <summary>
              <ChevronRight size={17} aria-hidden="true"/>
              <span>{a.event} · {a.target}</span>
              <small>
                {a.actor} · {date(a.at)} UTC
              </small>
            </summary>
            {Object.entries(a.changes).map(([k, [b, c]]) => (
              <div className="delta" key={k}>
                <b>{k}</b>
                <span>{String(b ?? "—")}</span>
                <span>→ {String(c ?? "—")}</span>
              </div>
            ))}
          </details>
        ))}
        {n < events.length && (
          <button onClick={() => limit(n + 40)}>More events</button>
        )}
      </div>
    </>
  );
}
export function View(ctx) {
  const { page, p, open, go, auth, save, call } = ctx;
  const rows = current(p),
    active = rows.filter((r) => auth.active.includes(r.status)),
    assets = items(p);
  const [target, pick] = useState(""),
    [q, search] = useState(""),
    [max, more] = useState(40);
  const cards = (arr, render) => (
    <>
      <div className="gridCards">{arr.slice(0, max).map(render)}</div>
      {max < arr.length && (
        <button onClick={() => more(max + 40)}>Show more</button>
      )}
      {!arr.length && <div className="none">Nothing to display yet.</div>}
    </>
  );
  if(page==="Insights") return <Insights {...ctx}/>;
  if(page==="Integrity") return <Integrity {...ctx}/>;
  if (page === "Overview") return <Home {...ctx} />;
  if (page === "Findings") return <Findings {...ctx} />;
  if (page === "Reports") return <Reports {...ctx} />;
  if (page === "Activity log") return <Log {...ctx} />;
  if (page === "Engagement")
    return (
      <>
        <Summary
          title={p.name}
          action="Edit engagement"
          click={() => open("profile", p)}
        />
        <div className="gridCards">
          {Object.entries({
            Scope: ["client", "type", "scope", "exclusions", "authorization"],
            Delivery: [
              "assessor",
              "start",
              "end",
              "audience",
              "classification",
              "version",
              "retention",
            ],
            Methodology: ["method", "limitations", "summary", "company"],
          }).map(([t, fields]) => (
            <div key={t} className="box">
              <h3>{t}</h3>
              {fields.map((k) => (
                <div key={k} className="kv">
                  <small>{k}</small>
                  {p[k] || "—"}
                </div>
              ))}
            </div>
          ))}
        </div>
        <div className="row">
          <button onClick={() => open("image", { id: 0 })}>
            <FileImage />
            Logo or authorization image
          </button>
          <button onClick={() => go("Evidence")}>View files</button>
        </div>
      </>
    );
  if (page === "Assets")
    return (
      <>
        <Summary
          title={assets.length + " assets"}
          action="Add asset"
          click={() => open("asset")}
        />
        <input
          placeholder="Filter inventory"
          aria-label="Filter inventory"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        {cards(
          assets.filter((a) => a.name.toLowerCase().includes(q.toLowerCase())),
          (a) => (
            <div className="box" key={a.name}>
              <h3>{a.name}</h3>
              <p>
                {a.criticality} · {a.boundary || "Check scope"}
                <br />
                {a.owner || "No owner"}
              </p>
              <div className="cardActions">
                <button onClick={() => open("asset", a)}>Edit asset</button>
                <button onClick={() => go("Findings", { q: a.name })}>Findings</button>
              </div>
              {p.records
                .filter((r) => r.asset === a.name && r.kind === "Inventory")
                .map((r) => (
                  <details key={r.id}>
                    <summary>{r.title}</summary>
                    <pre>{r.evidence}</pre>
                    <button onClick={() => open("finding", r)}>
                      Review record
                    </button>
                  </details>
                ))}
            </div>
          ),
        )}
      </>
    );
  if (page === "Methodology")
    return (
      <>
        <Summary
          title="Assessment coverage"
          action="Add check"
          click={() => open("check")}
        />
        <Coverage p={p}/>
        {Object.entries(groups(p, auth)).map(([g, tasks]) => (
          <div key={g} className="box slab">
            <h3>{g}</h3>
            {tasks.map((name) => (
              <button
                key={name}
                className="line"
                onClick={() => open("check", { name, ...p.checks[name] })}
              >
                <ListChecks />
                <span>{name} {p.checks[name]?.owner} {p.checks[name]?.due} {p.checks[name]?.recordId && code(p.checks[name].recordId)}</span>
                <Status value={p.checks[name]?.state || "Pending"} />
                <ChevronRight />
              </button>
            ))}
          </div>
        ))}
      </>
    );
  if (page === "Knowledge base")
    return (
      <>
        <Summary
          title="Reusable findings"
          action="New template"
          click={() => open("template")}
        />
        <input type="search" aria-label="Search templates" placeholder="Search by title, category or CWE" value={q} onChange={e=>search(e.target.value)}/>
        {cards([...p.templates, ...auth.templates].filter(t=>Object.values(t).join(" ").toLowerCase().includes(q.toLowerCase())), (t, i) => (
          <div key={i} className="box templateCard">
            <div className="templateHeading">
              <small className="eyebrow">{t.cwe || t.category || "Workspace template"}</small>
              <h3>{t.title}</h3>
            </div>
            {t.description && <p>{t.description}</p>}
            <details>
              <summary>Guidance</summary>
              {Object.entries({
                "Business impact": t.impact, Recommendation: t.remedy,
                "Severity guidance": t.guidance, Reference: t.reference
              }).filter(([,value])=>value).map(([label,value])=>(
                <div key={label} className="guidanceItem"><b>{label}</b><p>{value}</p></div>
              ))}
            </details>
            <button onClick={() => open("finding", t)}>
              Use template <ArrowRight />
            </button>
          </div>
        ))}
      </>
    );
  if (page === "Advisories") {
    const links = rows.flatMap((r) =>
      r.advisories.map((a) => ({ ...a, id: r.id })),
    ).filter(a=>(!target||!a.decision||a.decision.stale||a.decision.verdict==="Needs review")&&[a.code,a.title,a.vendorProject,a.product].join(" ").toLowerCase().includes(q.toLowerCase()));
    return (
      <>
        <Summary
          title={
            (p.catalog.version || "No catalog") +
            " · " +
            p.catalog.count +
            " entries"
          }
          action="Load catalog"
          click={() => open("catalog")}
        >
          <p>
            Explicit CVE references in supplied evidence. Verify applicability
            separately.
          </p>
        </Summary>
        {p.catalogInfo&&<details className="box vfCard"><summary>{p.catalogInfo.filename} · {p.catalogInfo.loaded}</summary><code>{p.catalogInfo.sha256}</code></details>}
        <div className="row"><input type="search" aria-label="Search advisories" placeholder="CVE, product or vendor" value={q} onChange={e=>search(e.target.value)}/><button aria-pressed={!!target} onClick={()=>pick(target?"":"pending")}>{target?"Show all":"Needs review only"}</button></div>
        {cards(links, (a, i) => (
          <div className="box" key={i}>
            <h3>{a.code}</h3>
            <p>{a.title || "No local match"}</p>
            <p>{[a.vendorProject,a.product,a.score!=null&&"CVSS "+a.score,a.dateAdded&&"Added "+a.dateAdded,a.dueDate&&"Catalog deadline "+a.dueDate,a.knownRansomwareCampaignUse&&"Ransomware use · "+a.knownRansomwareCampaignUse].filter(Boolean).join(" · ")}</p>
            <p>{a.action}</p>
            {a.decision&&<p><strong>{a.decision.stale?"Recheck · context changed":a.decision.verdict}</strong> · {a.decision.actor} · {a.decision.at}<br/>{a.decision.note}</p>}
            <button onClick={()=>open("advisory",{id:a.id,code:a.code,verdict:a.decision?.stale?"Needs review":a.decision?.verdict||"Needs review",note:a.decision?.note||""})}>Review applicability</button>
            <button onClick={() => open("finding", p.records[a.id - 1])}>
              {code(a.id)} <ChevronRight />
            </button>
          </div>
        ))}
      </>
    );
  }
  if (page === "Evidence") {
    const list = Object.entries(p.files)
      .filter(([, a]) => !target || a.id === Number(target))
      .sort((a, b) =>
        a[1].stage === "Before" ? -1 : b[1].stage === "Before" ? 1 : 0,
      );
    return (
      <>
        <div className="row">
          <Select
            label="Linked finding"
            value={target ? code(target) : "All evidence"}
            items={[
              "All evidence",
              ...rows.map((r) => code(r.id) + " · " + r.title),
            ]}
            set={(v) =>
              pick(
                v === "All evidence"
                  ? ""
                  : String(Number(v.split(" ")[0].slice(3))),
              )
            }
          />
          <button
            disabled={!target}
            onClick={() => open("image", { id: Number(target) })}
          >
            <Camera />
            Add image
          </button>
          <button onClick={() => open("image", { id: 0 })}>
            Engagement image
          </button>
        </div>
        <p>
          Choose a finding to add before and after evidence. Select an image to
          inspect it at full size.
        </p>
        {cards(list, ([k, a]) => (
          <div key={k} className="box photo">
            <h3>
              {a.id ? code(a.id) : "Engagement"} · {a.stage}
            </h3>
            <Picture file={k} call={call} />
            <p>{a.caption}</p>
            <small>
              {a.actor} · {date(a.at)} UTC
            </small>
            <details>
              <summary>SHA-256</summary>
              <code className="imageHash">{a.hash}</code>
            </details>
            <button onClick={() => open("removeFile", { file: k })}>
              <Trash2 />
              Remove
            </button>
          </div>
        ))}
        <h3>Original records</h3>
        {cards(rows, (r) => (
          <div key={r.id} className="box">
            <small>
              {code(r.id)} · {r.source}
            </small>
            <h3>{r.title}</h3>
            <pre>{r.evidence}</pre>
            <button onClick={() => open("image", { id: r.id })}>
              <Camera />
              Attach image
            </button>
          </div>
        ))}
      </>
    );
  }
  if (page === "Risk")
    return (
      <>
        <Summary title="Technical severity & business risk">
          <p>
            Select a finding to calculate CVSS 3.1 or 4.0 and document your
            rating.
          </p>
        </Summary>
        {cards(rows, (r) => (
          <div key={r.id} className="box">
            <h3>
              {code(r.id)} · {r.title}
            </h3>
            <div className="row">
              <Badge r={r} />
              CVSS {r.score ?? "—"}
            </div>
            <p>
              Business risk · {r.business || "Unrated"}
              <br />
              Asset criticality · {p.assets[r.asset]?.criticality || "Unrated"}
            </p>
            <button onClick={() => open("finding", { ...r, showRisk: true })}>
              Assess risk
            </button>
          </div>
        ))}
      </>
    );
  if (page === "Remediation")
    return (
      <div className="board">
        {[
          "Confirmed",
          "In progress",
          "Ready for retest",
          "Reopened",
          "Risk accepted",
          "Resolved",
        ].map((s) => (
          <section key={s}>
            <h3>
              {s}
              <small>{count(rows, "status", s)}</small>
            </h3>
            {rows
              .filter((r) => r.status === s)
              .slice(0, max)
              .map((r) => (
                <button
                  className="box ticket"
                  key={r.id}
                  onClick={() => open("finding", r)}
                >
                  <Badge r={r} />
                  <b>{r.title}</b>
                  <small>
                    {code(r.id)} · {r.owner || "Unassigned"}
                  </small>
                  <small className={late(r) ? "late" : ""}>
                    {r.due || "No deadline"}
                  </small>
                </button>
              ))}
            {count(rows, "status", s) > max && (
              <button onClick={() => more(max + 40)}>More</button>
            )}
          </section>
        ))}
      </div>
    );
  if (page === "Retesting")
    return (
      <>
        <Summary title="Verification queue">
          <p>
            Confirm the implemented change, record fresh evidence and resolve or
            reopen.
          </p>
        </Summary>
        {cards(
          rows.filter((r) =>
            ["Ready for retest", "Reopened", "Resolved"].includes(r.status),
          ),
          (r) => (
            <div className="box" key={r.id}>
              <Status value={r.status} />
              <h3>{r.title}</h3>
              <p>{r.remedy}</p>
              <details>
                <summary>Before & after</summary>
                <pre>{r.evidence}</pre>
                <pre>
                  {[...r.history].reverse().find((e) => e.after)?.after ||
                    "Awaiting evidence"}
                </pre>
              </details>
              <div className="cardActions">
                <button onClick={() => open("finding", r)}>Review outcome</button>
                <button onClick={() => open("image", { id: r.id })}>Attach</button>
              </div>
            </div>
          ),
        )}
      </>
    );
  return null;
}
