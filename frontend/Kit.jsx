import React, { useState, useEffect, useRef } from "react";
import {
  ChevronDown,
  Check,
  CircleAlert,
  UploadCloud,
  ImagePlus,
  Undo2,
  Lock,
  ArrowRight,
} from "lucide-react";
export const today = () =>
  new Date(Date.now() - new Date().getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 10);
export const code = (n) => "VF-" + String(n).padStart(3, "0");
export const date = (t) => t?.slice(0, 16).replace("T", " ");
export const options = (values) =>
  values.map((v) => <option key={v}>{v}</option>);
export function Select({ label, value, set, items, disabled = false }) {
  const [open, show] = useState(false),
    btn = useRef(),
    list = useRef();
  useEffect(() => {
    if (open)
      list.current.children[Math.max(0, items.indexOf(value))]?.focus({
        preventScroll: true,
      });
  }, [open]);
  return (
    <div
      className="pick"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) show(false);
      }}
      onKeyDown={(e) => {
        if (open && e.key === "Escape") {
          e.preventDefault();
          e.stopPropagation();
          show(false);
          btn.current.focus();
          return;
        }
        if (["ArrowDown", "ArrowUp", "Home", "End"].includes(e.key)) {
          e.preventDefault();
          if (!open) {
            show(true);
            return;
          }
          const n = items.length,
            i = Array.from(list.current.children).indexOf(e.target);
          list.current.children[
            e.key === "Home"
              ? 0
              : e.key === "End"
                ? n - 1
                : (i + n + (e.key === "ArrowDown" ? 1 : -1)) % n
          ]?.focus();
        }
      }}
    >
      <button
        type="button"
        disabled={disabled}
        ref={btn}
        aria-label={label + ", " + value}
        aria-expanded={open}
        aria-haspopup="listbox"
        onClick={() => show(!open)}
      >
        <span>{value || label}</span>
        <ChevronDown />
      </button>
      {open && (
        <div role="listbox" aria-label={label} ref={list}>
          {items.map((i) => (
            <button
              type="button"
              key={i}
              role="option"
              aria-selected={value === i}
              onClick={() => {
                set(i);
                show(false);
                btn.current.focus();
              }}
            >
              {i}
              {i === value && <Check />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
export function useDraft(seed = {}) {
  const [d, put] = useState(seed),
    [issues, flag] = useState({});
  function set(k, v) {
    put((x) => ({ ...x, [k]: v }));
    flag((x) => ({ ...x, [k]: "" }));
  }
  function f(k, label, type = "", needed = false, hint = "") {
    const props = {
      name: k,
      value: d[k] ?? "",
      onChange: (e) => set(k, e.target.value),
      placeholder: hint,
      "aria-label": label,
      "aria-required": needed,
      "aria-invalid": !!issues[k],
      "aria-describedby": issues[k] ? "err-" + k : undefined,
    };
    const control = Array.isArray(type) ? (
      <Select label={label} value={d[k]} set={(v) => set(k, v)} items={type} />
    ) : type === "area" ? (
      <textarea {...props} rows={3} />
    ) : (
      <input
        type={type || "text"}
        {...props}
        autoComplete={type === "password" ? "off" : undefined}
      />
    );
    return (
      <div className="field" key={k}>
        <span>
          {label}
          {needed && <em> *</em>}
        </span>
        {control}
        {issues[k] && (
          <span className="fieldError" id={"err-" + k}>
            <CircleAlert />
            {issues[k]}
          </span>
        )}
      </div>
    );
  }
  function submit(fn) {
    return (e) => {
      e.preventDefault();
      const bad = {};
      let first;
      for (const el of e.currentTarget.elements) {
        if (!el.name) continue;
        if (
          (el.getAttribute("aria-required") === "true" && !el.value.trim()) ||
          !el.validity.valid
        ) {
          bad[el.name] =
            "Enter a valid " +
            el.getAttribute("aria-label").toLowerCase() +
            ".";
          first ??= el;
        }
      }
      flag(bad);
      if (first) {
        first.focus();
        return;
      }
      fn(d);
    };
  }
  return { d, set, put, f, submit };
}
export const Pair = ({ children }) => <div className="pair">{children}</div>;
export const Save = ({ children, busy }) => (
  <button disabled={busy} className="primary">
    {busy ? "Saving…" : children}
    <ArrowRight />
  </button>
);
export const bytes = (file) =>
  new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(r.result.split(",")[1]);
    r.onerror = () => reject(Error("Cannot read the file."));
    r.readAsDataURL(file);
  });
export function Drop({ label, file, set, accept }) {
  return (
    <label className="dropzone">
      <UploadCloud />
      <b>{file?.name || label}</b>
      <small>{file ? "Choose another file" : "Drop here or browse"}</small>
      <input
        title=""
        type="file"
        aria-label={label}
        accept={accept}
        onChange={(e) => set(e.target.files[0])}
      />
    </label>
  );
}
export function Upload({ catalog, save, busy }) {
  const [file, set] = useState(),
    [err, error] = useState("");
  return (
    <form
      noValidate
      onSubmit={async (e) => {
        e.preventDefault();
        if (!file || !file.size || file.size > 5e6)
          return error("Choose a nonempty file up to 5 MB.");
        try {
          save("import", {
            data: await bytes(file),
            filename: file.name,
            catalog,
          });
        } catch (e) {
          error(e.message);
        }
      }}
    >
      <h2>{catalog ? "Replace advisory catalog" : "Import report"}</h2>
      <p>
        {catalog
          ? "Choose a local KEV JSON snapshot. This replaces the workspace catalog."
          : "CSV, HTML, manual JSON, Nessus, Burp, ZAP, OpenVAS or Nmap XML. Exact matches will be linked. Review similar findings after import."}{" "}
        Up to 5 MB.
      </p>
      <Drop
        file={file}
        set={(v) => {
          set(v);
          error("");
        }}
        label={catalog ? "Choose catalog" : "Choose report"}
        accept={catalog ? ".json" : ".csv,.xml,.nessus,.json,.html,.htm"}
      />
      {err && <p className="fieldError">{err}</p>}
      <Save busy={busy}>Import</Save>
    </form>
  );
}
export function Rules({value=""}) {
  const checks = [["8–256 characters", [...value].length>=8 && [...value].length<=256],
    ["Uppercase", /\p{Uppercase}/u.test(value)], ["Lowercase", /\p{Lowercase}/u.test(value)],
    ["Number", /\p{Nd}/u.test(value)], ["Symbol", /[^\p{L}\p{N}\s\p{C}]/u.test(value)]];
  return <div className="rules">
    {checks.map(([label,ok])=><span key={label} className={ok?"met":""}>{ok?"✓":"○"} {label}</span>)}
    <small>Choose a unique passphrase. Aim for 15 or more characters.</small>
  </div>
}

export function Recovery({mode,save,busy,change,enabled,secret}) {
  const {f,d,submit}=useDraft()
  const recover=mode==="recover", issue=mode==="issue";
  if (mode==="secret") return <>
    <h2>Save your recovery key</h2>
    <p>This key is shown once. Store it separately from the vault, such as in a password manager. Anyone with the key and the local vault files can reset access.</p>
    <code className="secretKey" tabIndex={0}>{secret}</code>
    <small>After a reset, create a new key. Encrypted backups still require their own passphrase.</small>
    <button className="primary finishKey" onClick={()=>change("manage")}>I saved my key</button>
  </>
  if (recover && !enabled) return <>
    <h2>Recovery unavailable</h2>
    <p>No matching local recovery file was found. If you saved an encrypted backup and know its passphrase, restore it in an empty profile. Keep the current vault intact.</p>
    <p>Without your passphrase or a previously configured recovery key, this vault cannot be unlocked.</p>
    <button onClick={()=>change("unlock")}>Back to unlock</button>
  </>
  return <form noValidate onSubmit={submit(v=>save(mode,v))}>
    <h2>{issue?"Set up recovery":recover?"Reset passphrase":"Change passphrase"}</h2>
    <p>{issue?"Confirm your current passphrase to generate a recovery key. Save the key offline. This replaces any existing local recovery key.": "Your records will be encrypted again. This signs you out and retires the current recovery key. Create a new key after unlocking."}</p>
    {recover ? f("recovery","Recovery key","password",true) : f("current","Current passphrase","password",true)}
    {!issue && <>{f("password","New passphrase","password",true)}<Rules value={d.password}/>{f("confirm","Confirm passphrase","password",true)}</>}
    <Save busy={busy}>{issue?"Generate recovery key":recover?"Reset passphrase":"Change passphrase"}</Save>
    <button type="button" className="link" onClick={()=>change(recover?"unlock":"manage")}>{recover?"Back to unlock":"Back to settings"}</button>
  </form>
}

export function Entry({ mode, info, run, busy, change }) {
  const { f, d, submit } = useDraft(),
    [file, set] = useState(),
    [legacy, migrate] = useState(info.legacy),
    [err, error] = useState("");
  const login = mode === "unlock",
    restore = mode === "restore";
  return (
    <form
      noValidate
      onSubmit={submit(async (v) => {
        if (!login && v.password !== v.confirm)
          return error("Passphrases don’t match.");
        if (restore && (!file || file.size > 64000048))
          return error("Choose a VAPTForge backup up to 64 MB.");
        try {
          run(mode, {
            ...v,
            legacy: legacy && !restore,
            data: restore ? await bytes(file) : undefined,
          });
        } catch (e) {
          error(e.message);
        }
      })}
    >
      <h2>
        {login
          ? "Unlock your vault"
          : restore
            ? "Restore encrypted backup"
            : "Protect your workspace"}
      </h2>
      <p>
        {login
          ? "Enter your name for the activity log and your vault passphrase."
          : restore ? "Use the original backup passphrase. You can change it after restoring."
          : "After setup, create a recovery key in Settings in case you forget your passphrase."}
      </p>
      {restore && (
        <Drop label="Choose backup" file={file} set={set} accept=".vf4" />
      )}
      {f("actor", "Reviewer name", "", true)}
      {f(
        "password",
        restore ? "Backup passphrase" : "Vault passphrase",
        "password",
        true,
      )}
      {mode==="initialize" && <Rules value={d.password}/>}
      {!login && f("confirm", "Confirm passphrase", "password", true)}
      {mode === "initialize" && info.legacy && (
        <label className="tick">
          <input
            type="checkbox"
            checked={legacy}
            onChange={(e) => migrate(e.target.checked)}
          />
          Copy local v3 records into the vault. The original remains
          unencrypted.
        </label>
      )}
      {err && <p className="fieldError">{err}</p>}
      <Save busy={busy}>
        {login ? "Unlock vault" : restore ? "Restore vault" : "Create vault"}
      </Save>
      {login && <button type="button" className="link" onClick={()=>change("recover")}>Forgot passphrase?</button>}
      {!login && (
        <button
          className="link"
          type="button"
          onClick={() => change(restore ? "initialize" : "restore")}
        >
          {restore ? "Back to setup" : "Restore from an encrypted backup"}
        </button>
      )}
    </form>
  );
}
export function ImageEditor({ id, save, busy }) {
  const { f, d, submit } = useDraft({ stage: id ? "Before" : "Logo" }),
    [file, set] = useState(),
    [err, error] = useState(""),
    [tool, choose] = useState("Redact");
  const canvas = useRef(),
    original = useRef(),
    start = useRef(),
    [ready, show] = useState(false);
  function load(v) {
    set(v);
    error("");
    show(false);
    if (!v || v.size > 5000000 || !["image/png", "image/jpeg"].includes(v.type))
      return error("Choose a PNG or JPEG up to 5 MB.");
    const im = new Image(),
      url = URL.createObjectURL(v);
    im.onload = () => {
      URL.revokeObjectURL(url);
      original.current = im;
      reset();
    };
    im.onerror = () => {
      URL.revokeObjectURL(url);
      error("Cannot read this image.");
    };
    im.src = url;
  }
  function reset() {
    const im = original.current,
      c = canvas.current,
      s = Math.min(1, 1600 / Math.max(im.width, im.height));
    c.width = im.width * s;
    c.height = im.height * s;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, c.width, c.height);
    ctx.drawImage(im, 0, 0, c.width, c.height);
    show(true);
  }
  function point(e) {
    const c = canvas.current,
      r = c.getBoundingClientRect();
    return [
      ((e.clientX - r.left) * c.width) / r.width,
      ((e.clientY - r.top) * c.height) / r.height,
    ];
  }
  return (
    <form
      noValidate
      onSubmit={submit((v) => {
        if (!ready) return error("Choose an image first.");
        const data = canvas.current.toDataURL().split(",")[1];
        if (data.length > 6666666) return error("Use a smaller image.");
        save("attach", { ...v, id, data });
      })}
    >
      <h2>{id ? "Add evidence" : "Engagement image"}</h2>
      <Drop
        label="Choose screenshot or image"
        file={file}
        set={load}
        accept="image/png,image/jpeg"
      />
      {ready && (
        <>
          <div className="row">
            {["Redact", "Highlight"].map((t) => (
              <button
                key={t}
                type="button"
                className={tool === t ? "selected" : ""}
                onClick={() => choose(t)}
              >
                {t}
              </button>
            ))}
            <button type="button" onClick={reset}>
              <Undo2 />
              Reset
            </button>
          </div>
          <p>
            Drag a rectangle over the image. Only the edited pixels are saved.
            Check the result before sharing.
          </p>
        </>
      )}
      <canvas
        hidden={!ready}
        ref={canvas}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          start.current = point(e);
        }}
        onPointerUp={(e) => {
          if (!start.current) return;
          const [x, y] = start.current,
            [u, v] = point(e),
            ctx = canvas.current.getContext("2d");
          ctx.fillStyle = "#0c0d17";
          ctx.strokeStyle = "#ffba41";
          ctx.lineWidth = 5;
          if (tool === "Redact")
            ctx.fillRect(
              Math.floor(Math.min(x, u)),
              Math.floor(Math.min(y, v)),
              Math.ceil(Math.abs(u - x)) + 2,
              Math.ceil(Math.abs(v - y)) + 2,
            );
          else ctx.strokeRect(x, y, u - x, v - y);
          start.current = null;
        }}
      />
      {f(
        "stage",
        "Purpose",
        id ? ["Before", "After", "Supporting"] : ["Logo", "Authorization"],
      )}
      {f("caption", "Caption", "", true)}
      {err && <p className="fieldError">{err}</p>}
      <Save busy={busy}>Save image</Save>
    </form>
  );
}
