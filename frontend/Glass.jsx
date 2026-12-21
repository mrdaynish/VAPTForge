import { Field } from "./Forms";
import React, { useEffect, useRef, useState } from "react";
import {
  ShieldCheck,
  Fingerprint,
  LockKeyhole,
  ScanLine,
  ArrowRight,
  UploadCloud,
  FileCheck2,
  Github,
  Linkedin,
  Mail,
  ScrollText,
  Scale,
  X,
  FolderKanban,
  ChevronDown,
  Check,
  FolderPlus,
  Archive,
  Download,
  FilePlus2,
  BookOpen,
  ClipboardCheck,
} from "lucide-react";

export function Brand() {
  return (
    <div className="brand">
      <span>
        <ShieldCheck />
      </span>
      VAPT<b>Forge</b>
    </div>
  );
}

export function Welcome({ busy, create, manage, archived, locked }) {
  return (
    <div className="landing">
      <div className="mast">
        <Brand />
        {archived > 0 && (
          <button onClick={manage}>
            <Archive />
            Manage workspaces
          </button>
        )}
      </div>
      <section className="welcome box">
        <div className="intro">
          <small className="eyebrow">Assessment workspace</small>
          <h1>
            {locked ? "Resume your" : "Start your first"}
            <br />
            <span>assessment.</span>
          </h1>
          <p>
            Bring your reports, review evidence and track fixes in one private
            workspace on this device.
          </p>
          <button disabled={busy} className="primary" onClick={create}>
            {busy ? "Loading…" : locked ? "Unlock vault" : "Set up vault"}
            <ArrowRight />
          </button>
        </div>
        <div className="visual" aria-hidden="true">
          <div className="orbit" />
          <div className="orbit outer" />
          <div className="shield">
            <ShieldCheck />
          </div>
          <div className="satellite first">
            <Fingerprint />
          </div>
          <div className="satellite second">
            <LockKeyhole />
          </div>
          <div className="satellite third">
            <ScanLine />
          </div>
        </div>
      </section>
      <ProjectFooter />
    </div>
  );
}

const icons = {
  terms: ScrollText,
  privacy: LockKeyhole,
  license: Scale,
  create: FolderPlus,
  manage: Archive,
  export: Download,
  note: FilePlus2,
  catalog: BookOpen,
  import: UploadCloud,
};
export function Panel({ modal, close, busy, children }) {
  const ref = useRef(null);
  const Icon = icons[modal?.kind || modal] || ClipboardCheck;
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    const first = dialog.querySelector(
      "input:not([type=file]), textarea, select",
    );
    if (first) first.focus({ preventScroll: true });
    return () => dialog.close();
  }, []);
  return (
    <dialog
      className={"box dialog " + (typeof modal === "object" ? "review" : "")}
      aria-label={typeof modal === "object" ? modal.kind === "jump" ? "Quick find" : modal.title : modal}
      ref={ref}
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) close();
      }}
      onClick={(event) => {
        if (event.target !== ref.current || busy) return;
        const rect = ref.current.getBoundingClientRect();
        if (
          event.clientX < rect.left ||
          event.clientX > rect.right ||
          event.clientY < rect.top ||
          event.clientY > rect.bottom
        )
          close();
      }}
    >
      <div className="panelTop">
        <span className="tile">
          <Icon />
        </span>
        <button
          disabled={busy}
          className="iconButton"
          aria-label="Close"
          onClick={close}
        >
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}

export function FileField({ catalog = false, compare }) {
  const [filename, setFilename] = useState("");
  const [over, setOver] = useState(false);
  return (
    <label
      className={"dropzone " + (over ? "over" : "")}
      onDragEnter={() => setOver(true)}
      onDragLeave={() => setOver(false)}
      onDrop={() => setOver(false)}
    >
      {filename ? <FileCheck2 /> : <UploadCloud />}
      <b>
        {filename ||
          (compare
            ? "Choose an earlier JSON export"
            : "Choose a file or drop it here")}
      </b>
      <small>
        {filename
          ? "Choose another file"
          : catalog || compare
            ? "JSON"
            : "CSV, HTML, JSON, XML or Nessus"}
      </small>
      <Field
        type="file"
        name="report"
        aria-label={compare ? "Earlier snapshot" : "File"}
        required={!compare}
        accept={
          catalog || compare ? ".json" : ".csv,.html,.htm,.xml,.nessus,.json"
        }
        onChange={(e) => {
          const file = e.target.files[0];
          setFilename(file?.name || "");
          setOver(false);
          if (compare && file) compare(file);
        }}
      />
    </label>
  );
}

export function WorkspacePicker({ projects, project, busy, choose }) {
  const [open, setOpen] = useState(false);
  const root = useRef(null),
    trigger = useRef(null),
    list = useRef(null);
  const active = projects.findIndex((p) => p.name === project);
  const search = useRef({ value: "", time: 0 });
  useEffect(() => {
    if (!open) return;
    list.current.children[active]?.focus();
    const outside = (e) => {
      if (!root.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener("pointerdown", outside);
    return () => document.removeEventListener("pointerdown", outside);
  }, [open, active]);
  function close() {
    setOpen(false);
    trigger.current.focus();
  }
  function keys(e) {
    if (e.key === "Escape" && open) {
      e.stopPropagation();
      close();
      return;
    }
    const items = list.current?.children;
    const index = items ? Array.from(items).indexOf(e.target) : -1;
    let next;
    if (e.key === "ArrowDown") next = index + 1;
    else if (e.key === "ArrowUp") next = index - 1;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = projects.length - 1;
    else if (
      open &&
      e.key.length === 1 &&
      e.key !== " " &&
      !e.ctrlKey &&
      !e.metaKey &&
      !e.altKey
    ) {
      const now = Date.now(),
        prev = search.current;
      const value =
        (now - prev.time < 700 ? prev.value : "") + e.key.toLowerCase();
      search.current = { value, time: now };
      next = projects.findIndex((p) => p.name.toLowerCase().startsWith(value));
      if (next < 0) return;
    } else return;
    e.preventDefault();
    if (!open) setOpen(true);
    else items[(next + projects.length) % projects.length].focus();
  }
  return (
    <div
      className="picker"
      ref={root}
      onKeyDown={keys}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false);
      }}
    >
      <button
        className="pickerTrigger"
        ref={trigger}
        aria-label={"Workspace, " + project}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? "workspaceList" : undefined}
        disabled={busy}
        onClick={() => setOpen(!open)}
      >
        <FolderKanban />
        <span>{project}</span>
        <ChevronDown />
      </button>
      {open && (
        <div
          id="workspaceList"
          ref={list}
          role="listbox"
          aria-label="Workspaces"
        >
          {projects.map((p) => (
            <button
              role="option"
              key={p.name}
              aria-selected={p.name === project}
              tabIndex={-1}
              onClick={() => {
                close();
                if (project !== p.name) choose(p.name);
              }}
            >
              <span>{p.name}</span>
              {project === p.name && <Check />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

const policies = {
  terms: [
    "Terms & conditions",
    [
      "Authorized use",
      "Only import reports and evidence you have permission to handle. Follow the scope and confidentiality requirements of each assessment.",
    ],
    [
      "Review before sharing",
      "Check findings against the original evidence. Remove sensitive details from reports before distributing them.",
    ],
    [
      "Software license",
      "VAPTForge is distributed under the MIT License. Its permission and warranty terms are available below.",
    ],
  ],
  privacy: [
    "Privacy & storage",
    [
      "On this device",
      "VAPTForge encrypts workspace records in a local .vf4 vault. Your browser keeps the session token in memory.",
    ],
    [
      "Your copies",
      "The vault and backups are encrypted. Exports, older databases and downloaded images are unencrypted. Archiving hides a workspace and keeps its records. Protect these files and remove old copies according to your retention policy.",
    ],
    [
      "External services",
      "The Windows app includes its dependencies. Source installs download packages. Assessment processing runs locally. External profile links open third-party sites. Never send private evidence in a support request.",
    ],
  ],
  license: [
    "MIT License",
    [
      "",
      'MIT License\n\nCopyright (c) 2026 Mohammad Danish\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the "Software"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n',
    ],
  ],
};

function ProjectFooter() {
  const [page, setPage] = useState(null);
  const email = window.VAPT_CONTACT?.trim();
  return (
    <footer className="projectFooter">
      <div className="footerGrid">
        <div>
          <h2>About VAPTForge</h2>
          <p>
            An open-source workspace for security assessments. Bring reports
            together, assign fixes and document retests before sharing the
            results.
          </p>
        </div>
        <div>
          <h3>Project</h3>
          {Object.entries(policies).map(([id, [label]]) => (
            <button key={id} onClick={() => setPage(id)}>
              {label}
            </button>
          ))}
        </div>
        <div>
          <h3>Contact</h3>
          <a
            href="https://github.com/mrdaynish"
            target="_blank"
            rel="noopener noreferrer"
          >
            <Github />
            GitHub
          </a>
          <a
            href="https://www.linkedin.com/in/mrdaynish"
            target="_blank"
            rel="noopener noreferrer"
          >
            <Linkedin />
            LinkedIn
          </a>
          {email && (
            <a href={"mailto:" + email}>
              <Mail />
              {email}
            </a>
          )}
        </div>
      </div>
      <div className="landingFoot">
        <span>© 2026 Mohammad Danish</span>
        <span>
          <i />
          Local storage · v5.0.0
        </span>
      </div>
      {page && (
        <Panel modal={page} close={() => setPage(null)}>
          <h2>{policies[page][0]}</h2>
          {policies[page].slice(1).map(([heading, copy]) => (
            <section key={heading}>
              {heading && <h3>{heading}</h3>}
              <p className="policyText">{copy}</p>
            </section>
          ))}
          {page === "terms" && (
            <button onClick={() => setPage("license")}>Read MIT License</button>
          )}
        </Panel>
      )}
    </footer>
  );
}
