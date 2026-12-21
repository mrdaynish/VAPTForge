import React, { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Search,
  LayoutDashboard,
  FolderKanban,
  Boxes,
  ListChecks,
  Layers,
  Images,
  ChartPie,
  BookOpen,
  History,
  ShieldCheck,
  Columns3,
  RefreshCw,
  FileDown,
  Settings2,
  Lock,
  Menu,
  X,
  Plus,
  FileUp,
  Download,
  Archive,
  Trash2,
  ChevronDown,
  ArrowRight,
  CalendarDays,
  Camera,
} from "lucide-react";
import { Brand, Welcome, Panel, WorkspacePicker } from "./Glass";
import { Recovery, Entry, ImageEditor, Upload, code } from "./Kit";
import { Finding, Editor } from "./Editors";
import { View } from "./Views";
import "./app.css";
import "./studio.css";
import "./polish.css";
import "./spacing.css";
import "./review.css";

const sections = {
  Workspace: {
    Overview: LayoutDashboard,
    Insights: ChartPie,
    Engagement: FolderKanban,
    Assets: Boxes,
    Methodology: ListChecks,
  },
  Assessment: {
    Findings: Layers,
    Evidence: Images,
    Risk: ChartPie,
    Advisories: ShieldCheck,
    "Knowledge base": BookOpen,
  },
  Delivery: {
    Remediation: Columns3,
    Retesting: RefreshCw,
    Reports: FileDown,
    Integrity: ShieldCheck,
    "Activity log": History,
  },
};
function download(blob, name) {
  const url = URL.createObjectURL(blob),
    el = document.createElement("a");
  el.href = url;
  el.download = name;
  el.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
function Jump({p, go, open, close}) {
  const [term, set] = useState("");
  const [index, select] = useState(0);
  const query = term.trim().toLowerCase();
  const results = Object.entries(sections).flatMap(([group, pages]) =>
    Object.entries(pages).filter(([name]) => name.toLowerCase().includes(query))
      .map(([name, Icon]) => ({Icon, name, group, run: () => {close(); go(name)}})));
  if (query) {
    for (const r of p.records) {
      if (results.length >= 30) break;
      if (!r.merged && r.kind === "Finding" &&
          [r.title, r.asset, code(r.id)].some(v => v.toLowerCase().includes(query)))
        results.push({Icon: Layers, name:r.title, group:code(r.id)+" · "+r.asset, run:()=>open("finding", r)});
    }
  }
  useEffect(()=>{document.getElementById("hit-"+index)?.scrollIntoView({block:"nearest"})},[index,term]);
  return <div className="jump">
    <h2>Quick find</h2>
    <input type="search" aria-label="Find pages or findings" role="combobox"
      aria-expanded="true" aria-controls="jump-list" aria-autocomplete="list"
      aria-activedescendant={results[index] ? "hit-"+index : undefined}
      placeholder="Page, finding ID, title or asset" value={term}
      onChange={e=>{set(e.target.value);select(0)}}
      onKeyDown={e=>{
        if (e.key==="Enter") {e.preventDefault();results[index]?.run()}
        if (results.length && ["ArrowUp","ArrowDown"].includes(e.key)){
          e.preventDefault(); select((index+(e.key==="ArrowUp"?-1:1)+results.length)%results.length)
        }
      }}/>
    <div role="listbox" id="jump-list" aria-label="Results">
      {results.map(({name,Icon,group,run},i)=>
        <button key={group+name} id={"hit-"+i} tabIndex={-1} role="option" aria-selected={index===i}
          onMouseDown={e=>e.preventDefault()} onClick={run}><Icon/><span>{name}<small>{group}</small></span><ArrowRight/></button>)}
    </div>
    <small role="note">{!results.length?"No matches in this workspace.":results.length===30?"First 30 matches. Type more to narrow your search.":"↑ ↓ Navigate   ·   Enter to open   ·   Esc to close"}</small>
  </div>
}
function App() {
  const [info, status] = useState(null),
    [auth, login] = useState(null),
    [state, read] = useState({ projects: [] }),
    [page, show] = useState("Overview"),
    [modal, dialog] = useState(null),
    [err, error] = useState(""),
    [busy, working] = useState(false),
    [note, notify] = useState(""),
    [menu, toggle] = useState(false),
    [f, filter] = useState({}),
    [fold, collapse] = useState({});
  const session = useRef(""),
    p = state.workspace,
    project = p?.name,
    active = state.projects.filter((x) => !x.archived);
  function go(name, next = {}) {
    show(name);
    filter(next);
    toggle(false);
    error("");
    window.scrollTo(0, 0);
  }
  function open(kind, seed = {}) {
    dialog({ kind, seed, title: kind });
    toggle(false);
    error("");
  }
  function close() {
    dialog(null);
    error("");
  }
  function reset() {
    session.current = "";
    login(null);
    read({ projects: [] });
    close();
    go("Overview");
    notify("");
    loadStatus();
  }
  async function loadStatus() {
    try {
      status(await (await fetch("/api/status")).json());
    } catch {
      error("Cannot reach the local service. Restart VAPTForge.");
    }
  }
  async function call(action, data = {}, blob = false) {
    const token = session.current;
    const res = await fetch("/api/" + action, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Forge": "local",
        "X-Session": token,
      },
      body: JSON.stringify({
        project,
        revision: state.revision,
        actor: auth?.actor,
        ...data,
      }),
    });
    if (token !== session.current) throw Error("Session changed.");
    if (res.status === 401) reset();
    if (!res.ok)
      throw Error(
        (await res.json().catch(() => ({}))).detail ||
          "Could not complete the request.",
      );
    return blob ? res.blob() : res.json();
  }
  async function run(task) {
    if (busy) return;
    working(true);
    error("");
    notify("");
    try {
      await task();
    } catch (e) {
      error(e.message);
    } finally {
      working(false);
    }
  }
  const load = async (name) =>
    read(await call("read", { project: name || null }));
  async function lock() {
    const old = session.current;
    reset();
    try {
      await fetch("/api/lock", {
        method: "POST",
        headers: { "X-Forge": "local", "X-Session": old },
        body: "{}",
      });
    } catch {}
  }
  useEffect(() => {
    loadStatus();
    const esc = (e) => {
      if (e.key === "Escape") toggle(false);
    };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, []);
  useEffect(() => {
    const id = setTimeout(() => notify(""), 3400);
    return () => clearTimeout(id);
  }, [note]);
  useEffect(() => {
    if (!auth) return;
    let last = Date.now(),
      ping = last;
    const activity = () => {
      if (Date.now() - last > state.minutes * 60000) {
        lock();
        return;
      }
      last = Date.now();
      if (last - ping > 30000) {
        ping = last;
        call("ping").catch(() => reset());
      }
    };
    const events = ["keydown", "pointerdown", "wheel", "touchstart"];
    events.forEach((e) => window.addEventListener(e, activity));
    const timer = setInterval(() => {
      if (Date.now() - last > state.minutes * 60000) lock();
    }, 3000);
    return () => {
      events.forEach((e) => window.removeEventListener(e, activity));
      clearInterval(timer);
    };
  }, [auth, state.minutes]);
  function enter(kind, values) {
    run(async () => {
      const result = await call(kind, values);
      session.current = result.token;
      await load();
      login({ ...result, actor: values.actor });
      await loadStatus();
      close();
    });
  }
  function save(kind, d) {
    run(async () => {
      if (kind === "issue") {
        const result = await call(kind,d);
        open("secret",result);
        await loadStatus();
        return;
      }
      if (kind==="change" || kind==="recover") {
        await call(kind,d);
        reset();
        open("unlock");
        notify("Passphrase updated. Unlock and set up a new recovery key.");
        return;
      }
      if (kind === "backup") {
        download(await call("backup", d, true), "VAPTForge-backup.vf4");
        close();
        notify("Encrypted backup downloaded");
        return;
      }
      if (kind === "settings") d.minutes = Number(d.minutes);
      if (kind === "profile")
        d = Object.fromEntries(
          Object.entries(d).filter(([, v]) => typeof v === "string"),
        );
      const result = await call(kind, d);
      if(kind==="revoke") await loadStatus();
      await load(result.project);
      close();
      if (["create", "archive", "delete"].includes(kind)) go("Overview");
      if (kind === "edit" && !d.id) go("Findings");
      notify(result.message);
    });
  }
  function output(d) {
    run(async () => {
      download(
        await call("export", d, true),
        "VAPTForge-" + d.profile + "." + d.format,
      );
      notify("Report exported · store securely");
    });
  }
  const k = modal?.kind,
    s = modal?.seed;
  useEffect(() => {
    if(!auth || !p || modal || busy) return;
    function shortcut(e){
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase()==="k" && !e.altKey){
        e.preventDefault(); open("jump");
      }
    }
    window.addEventListener("keydown", shortcut);
    return ()=>window.removeEventListener("keydown",shortcut);
  },[auth,p,modal,busy]);
  const gettingStarted = page === "Overview" && p && !p.records.length;
  const ctx = {
    page,
    p,
    auth,
    save,
    go,
    open,
    call,
    busy,
    f,
    filter,
    revision:state.revision, downloadFile:download, download: output,
  };
  const props = { p, auth, save, call, busy, seed: s };
  return (
    <>
      <div className="sky" aria-hidden="true">
        <div className="rays" />
      </div>
      {note && <p role="status">{note}</p>}
      {!auth ? (
        <main>
          {err && !modal && <p role="alert">{err}</p>}
          <Welcome
            locked={info?.exists}
            busy={!info || busy}
            create={() => open(info.exists ? "unlock" : "initialize")}
          />
        </main>
      ) : !p ? (
        <main className="landing">
          <div className="mast">
            <Brand />
            <div className="row">
              <button onClick={() => open("manage")}>Manage workspaces</button>
              <button onClick={lock}>
                <Lock /> Lock
              </button>
            </div>
          </div>
          <section className="box empty">
            <span className="tile">
              <FolderKanban />
            </span>
            <h2>Create an assessment workspace</h2>
            <p>Your encrypted vault is ready. Keep each engagement separate.</p>
            {!info?.recovery && <button onClick={()=>open("issue")}><ShieldCheck/>Set up recovery</button>}
            <button className="primary" onClick={() => open("create")}>
              <Plus />
              New workspace
            </button>
          </section>
          <small>Signed in as {auth.actor}</small>
          {err && !modal && <p role="alert">{err}</p>}
        </main>
      ) : (
        <>
          <div className="mobileHeader">
            <Brand />
            <button className="mobileSearch" aria-label="Quick find" onClick={()=>open("jump")}><Search/></button>
            <button aria-expanded={menu} aria-label="Menu" onClick={() => toggle(!menu)}>
              {menu ? <X /> : <Menu />}
            </button>
          </div>
          {menu && <div className="shade" onClick={() => toggle(false)} />}
          <aside className={menu ? "shown" : ""}>
            <Brand />
            <small>Engagement</small>
            <WorkspacePicker
              projects={active}
              project={project}
              busy={busy}
              choose={(name) =>
                run(async () => {
                  await load(name);
                  go("Overview");
                })
              }
            />
            <button className="newWorkspace" onClick={() => open("create")}>
              <Plus />
              New workspace
            </button>
            <button className="jumpTrigger" aria-keyshortcuts="Control+k Meta+k" onClick={()=>open("jump")}><Search/>Quick find<kbd>Ctrl K</kbd></button>
            <nav>
              {Object.entries(sections).map(([title, links]) => (
                <div key={title}>
                  <button
                    className="navGroup"
                    aria-expanded={!fold[title]}
                    onClick={() => collapse({ ...fold, [title]: !fold[title] })}
                  >
                    {title}
                    <ChevronDown />
                  </button>
                  {!fold[title] &&
                    Object.entries(links).map(([name, I]) => (
                      <button
                        className={page === name ? "active" : ""}
                        aria-current={page === name ? "page" : undefined}
                        key={name}
                        onClick={() => go(name)}
                      >
                        <I />
                        {name}
                      </button>
                    ))}
                </div>
              ))}
            </nav>
            <div className="sideFoot">
              <button onClick={() => open("manage")}>
                <Settings2 />
                Settings
              </button>
              <button onClick={lock} aria-label="Lock vault">
                <Lock />
              </button>
            </div>
          </aside>
          <main className="workspace" aria-busy={busy}>
            <div className="page" key={project + page}>
              <header>
                <div>
                  <small>{project}</small>
                  <h1>{page}</h1>
                </div>
                <div className={gettingStarted ? "buttons minimal" : "buttons"}>
                  <div className="refreshWrap">
                    <button
                      className="iconButton refresh"
                      aria-label="Refresh workspace"
                      disabled={busy}
                      onClick={() =>
                        run(async () => {
                          await load(project);
                          notify("Updated");
                        })
                      }
                    >
                      <RefreshCw />
                    </button>
                    <span className="refreshTip">Refresh workspace</span>
                  </div>
                  {!gettingStarted && <>
                  <button onClick={() => open("import")}>
                    <FileUp />
                    Import report
                  </button>
                  {page !== "Reports" && (
                    <button onClick={() => go("Reports")}>
                      <FileDown />
                      Reports
                    </button>
                  )}
                  <button className="primary" onClick={() => open("finding")}>
                    <Plus />
                    Add finding
                  </button>
                  </>}
                </div>
              </header>
              <div className="context">
                <span>
                  <i />
                  {p.type || "Assessment"}
                </span>
                <span>{p.client || "Private engagement"}</span>
                <span>{auth.actor}</span>
                <span className="protected"><Lock size={13}/> Encrypted · {state.minutes} min lock</span>
              </div>
              {err && !modal && <p role="alert">{err}</p>}
              {p.retention &&
                p.retention <= new Date().toISOString().slice(0, 10) && (
                  <p role="alert">
                    Data retention review due. Review the engagement and stored
                    copies.
                  </p>
                )}
              <View {...ctx} />
            </div>
          </main>
        </>
      )}
      {modal && (
        <Panel key={k} modal={modal} busy={busy} close={close}>
          {err && <p role="alert">{err}</p>}
          {["initialize", "restore", "unlock"].includes(k) && (
            <Entry info={info} mode={k} run={enter} busy={busy} change={open} />
          )}
          {["change","recover","issue","secret"].includes(k) &&
            <Recovery mode={k} secret={s?.secret} save={save} busy={busy} change={open} enabled={info?.recovery}/>}
          {k === "jump" && <Jump p={p} go={go} open={open} close={close}/>}
          {k === "finding" && <Finding {...props} />}
          {[
            "create",
            "profile",
            "asset",
            "settings",
            "check",
            "template","advisory","compare","revoke",
            "backup",
            "delete",
          ].includes(k) && <Editor {...props} kind={k} />}
          {k === "image" && <ImageEditor id={s.id} save={save} busy={busy} />}
          {["import", "catalog"].includes(k) && (
            <Upload catalog={k === "catalog"} save={save} busy={busy} />
          )}
          {k === "manage" && (
            <>
              <h2>Settings</h2>
              <p>
                VAPTForge 5.0 · {auth.actor} · Automatic lock after{" "}
                {state.minutes} minutes
              </p>
              <div className="row">
                <button
                  onClick={() =>
                    open("settings", { minutes: String(state.minutes) })
                  }
                >
                  <Lock />
                  Auto-lock
                </button>
                <button onClick={() => open("backup")}>
                  <Download />
                  Encrypted backup
                </button>
              </div>
              <section className="recoveryPanel">
                <h3>Vault access</h3>
                <p>{info?.recovery ? "Recovery key configured. Keep it separate from this device." : "Create a recovery key before you need it."}</p>
                <div className="row">
                  <button onClick={()=>open("issue")}><ShieldCheck/>{info?.recovery?"Replace recovery key":"Set up recovery"}</button>
                  {info?.recovery && <button onClick={()=>open("revoke")}>Disable recovery</button>}
                  <button onClick={()=>open("change")}><Lock/>Change passphrase</button>
                </div>
              </section>
              <h3>Manage workspaces</h3>
              {p && (
                <button onClick={() => open("archive", { project })}>
                  <Archive />
                  Archive {project}
                </button>
              )}
              {state.projects
                .filter((x) => x.archived)
                .map((x) => (
                  <div className="row" key={x.name}>
                    <button
                      onClick={() => save("archive", { project: x.name })}
                    >
                      Restore {x.name}
                    </button>
                    <button onClick={() => open("delete", { project: x.name })}>
                      <Trash2 />
                      Delete
                    </button>
                  </div>
                ))}
              <h3>Software updates</h3>
              <p>
                Check the release notes and verify the signed package before
                replacing your installation.
              </p>
              <a
                href="https://github.com/mrdaynish/VAPTForge/releases"
                target="_blank"
                rel="noreferrer"
              >
                View GitHub releases <ArrowRight />
              </a>
            </>
          )}
          {["removeFile", "merge", "archive"].includes(k) && (
            <>
              <h2>
                {
                  {
                    removeFile: "Remove this image?",
                    merge: "Link these records?",
                    archive: "Archive workspace?",
                  }[k]
                }
              </h2>
              <p>
                {
                  {
                    removeFile:
                      "This removes the saved image from this vault. Backups are unaffected.",
                    merge:
                      "The earlier finding keeps its decision. The second record and its evidence remain linked and are excluded from active totals.",
                    archive:
                      "The workspace remains in the vault. Restore it from Settings.",
                  }[k]
                }
              </p>
              <button
                className="primary"
                disabled={busy}
                onClick={() =>
                  save(k, k === "merge" ? { id: s.id, merge: true } : s)
                }
              >
                Confirm
              </button>
            </>
          )}
        </Panel>
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
