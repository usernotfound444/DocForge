import { checkpoint, drain, Recovery } from "./queue";
import { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import { open, confirm } from "@tauri-apps/plugin-dialog";
import { invoke } from "@tauri-apps/api/core";
import { getCurrentWindow } from "@tauri-apps/api/window";
import {
  House,
  FilePenLine,
  Blocks,
  RefreshCw,
  ScanText,
  Signature,
  ShieldCheck,
  Layers,
  Columns2,
  History,
  Settings,
  Moon,
  Sun,
  Search,
  FolderOpen,
  ArrowUpRight,
  Files,
  Minimize2,
  Scissors,
  FileText,
  Star,
  X,
  Plus,
  Undo2,
  Redo2,
  Check,
  HardDrive,
  LockKeyhole,
  ChevronRight,
  Trash2,
  PanelLeftClose,
} from "lucide-react";
import { groups, file, size, base, Mark, advice, pdf } from "./model";
import { Viewer, bytes } from "./viewer";
import logo from "../branding.svg";
import "./style.css";
const icons = [
  House,
  FilePenLine,
  Blocks,
  RefreshCw,
  ScanText,
  Signature,
  ShieldCheck,
  Layers,
  Columns2,
  History,
  Settings,
];
const quick = [
  [1, "Edit", "Edit PDF", "Text, images & markup", FilePenLine, "purple"],
  [2, "Merge", "Merge PDFs", "Combine multiple files", Files, "blue"],
  [2, "Compress", "Compress", "Reduce document size", Minimize2, "mint"],
  [
    3,
    "Images to PDF",
    "Convert files",
    "PDF, images & Office",
    RefreshCw,
    "gold",
  ],
  [4, "OCR", "Scan & OCR", "Recognize printed text", ScanText, "pink"],
  [2, "Split", "Split PDF", "Divide into smaller files", Scissors, "cyan"],
] as const;
type Recent = {
  path: string;
  star?: boolean;
  collection?: string;
  count?: number;
  time: string;
};
type Result = {
  paths: string[];
  notes: string;
  before: number;
  after: number;
  seconds: number;
  error?: string;
};
const init = {
  range: "",
  name: "{file} - {tool}",
  step: 1,
  margin: 18,
  width: 595,
  height: 842,
  angle: 90,
  dpi: 144,
  quality: 76,
  format: "PNG",
  mode: "Lossless",
  text: "",
  replacement: "",
  lang: "eng",
  fieldType: "Text",
  change: "Rename",
  deskew: false,
  corners: "",
  partial: false,
  cert: "",
  secret: "",
  trim: false,
  auto: false,
  enhance: false,
  noise: false,
  threshold: false,
  copy: true,
  print: true,
  user: "",
  owner: "",
  password: "",
  workers: 1,
};
function saved<T>(
  key: string,
  fallback: T,
): [T, (v: T | ((t: T) => T)) => void] {
  const [v, s] = useState<T>(
    () => JSON.parse(localStorage.getItem(key) ?? "null") ?? fallback,
  );
  useEffect(() => localStorage.setItem(key, JSON.stringify(v)), [v]);
  return [v, s];
}
const day = () => new Date().toLocaleString();
function App() {
  const [section, P] = useState(0),
    [op, O] = useState(""),
    [files, L] = useState<string[]>([]),
    [cfg, C] = useState(init),
    [style, D] = useState(base),
    [search, Q] = useState(""),
    [filter, F] = useState(""),
    [collapsed, B] = useState(false),
    [log, G] = useState<string[]>([]),
    [failed, E] = useState<string[]>([]),
    [busy, S] = useState(false),
    [paused, U] = useState(false),
    [progress, J] = useState(0),
    [res, R] = useState<Result>(),
    [review, V] = useState(""),
    [compare, A] = useState(""),
    [count, N] = useState(0);
  const [dark, T] = saved("dark", false),
    [history, H] = saved("history", true),
    [recent, M] = saved<Recent[]>("recent", []),
    [folder, Y] = saved("folder", ""),
    [records, K] = saved<string[]>("records", []);
  const [recovery, recover] = useState<Recovery | null>(() =>
    JSON.parse(localStorage.getItem("interrupted") || "null"),
  );
  function dismiss() {
    localStorage.removeItem("interrupted");
    recover(null);
  }
  const [engines, setEngines] = useState([false, false]);
  useEffect(() => {
    invoke<boolean[]>("engines").then(setEngines);
  }, [section, op]);
  const stop = useRef(false),
    pause = useRef(false),
    input = useRef<HTMLInputElement>(null);
  const [source, setSource] = useState({ digest: "", bytes: 0 });
  const [proof, setProof] = useState<{
    image: string;
    count: number;
    index: number;
    before: number;
    after: number;
  }>();
  const [undo, W] = useState<Mark[][]>([[]]),
    [redo, Z] = useState<Mark[][]>([]);
  const marks = undo.at(-1)!,
    path = files[0] || "",
    batch = section === 7;
  function change(m: Mark[]) {
    W((u) => [...u.slice(-79), m]);
    Z([]);
  }
  function reset() {
    W([[]]);
    Z([]);
    A("");
    R(undefined);
    G([]);
    E([]);
  }
  function choose(i: number, o = groups[i][1] || "") {
    if (busy) return;
    if (marks.length && !window.confirm("Discard pending page marks?")) return;
    reset();
    P(i);
    O(o);
    Q("");
    F("");
    C({
      ...init,
      password: cfg.password,
      text:
        o === "Watermark"
          ? "Page {page} of {pages}"
          : o === "Fill"
            ? "{}"
            : o === "Edit"
              ? "Your text"
              : "",
    });
    D({
      ...base,
      kind: o === "Redact" ? "Redact" : "Text",
      text: o === "Edit" ? "Your text" : "",
      ...(o === "Background"
        ? { kind: "Fill color", x: 0, y: 0, w: 1, h: 1, color: "#e8eaff" }
        : {}),
      ...(o === "Watermark"
        ? {
            alpha: 0.36,
            y: 0.46,
            x: 0.15,
            w: 0.7,
            h: 0.15,
            size: 32,
            align: "Center",
          }
        : {}),
    });
  }
  function load(paths: string[], append = false) {
    if (!files.length) append = false;
    if (busy || !paths.length) return;
    if (
      !append &&
      marks.length &&
      !window.confirm("Discard pending page marks?")
    )
      return;
    const list = Array.from(new Set([...paths, ...files])).slice(0, 500);
    if (!append) {
      reset();
      N(0);
      V("");
      C((c) => ({ ...c, password: "", range: "" }));
    }
    L(append ? Array.from(new Set([...files, ...paths])).slice(0, 500) : list);
    if (!section || section >= 9) {
      const p = paths[0];
      choose(
        pdf(p) ? 1 : 3,
        pdf(p)
          ? "Edit"
          : /\.txt$/i.test(p)
            ? "Text to PDF"
            : /\.html?$/i.test(p)
              ? "HTML to PDF"
              : /\.(docx|xlsx|pptx)$/i.test(p)
                ? "Office to PDF"
                : "Images to PDF",
      );
      C((c) => ({ ...c, password: "" }));
    }
    if (history)
      M((old) =>
        [
          ...paths.map((path) => ({
            ...old.find((r) => r.path === path),
            path,
            time: day(),
          })),
          ...old.filter((r) => !paths.includes(r.path)),
        ].slice(0, 100),
      );
  }
  async function pick(append = false) {
    const paths = await open({
      multiple: true,
      filters: [
        {
          name: "Documents",
          extensions: [
            "pdf",
            "png",
            "jpg",
            "jpeg",
            "tif",
            "tiff",
            "bmp",
            "webp",
            "txt",
            "html",
            "htm",
            "docx",
            "xlsx",
            "pptx",
          ],
        },
      ],
    });
    if (paths) load(paths, append);
  }
  async function directory() {
    const dir = await open({ directory: true });
    if (dir) Y(dir);
  }
  function clear() {
    dismiss();
    M([]);
    K([]);
    Object.keys(localStorage)
      .filter((k) => k.startsWith("view:"))
      .forEach((k) => localStorage.removeItem(k));
  }
  useEffect(() => {
    invoke<string[]>("startup").then((files) => {
      if (files.length) load(files);
    });
  }, []);
  const handlers = useRef({ load, pick });
  handlers.current = { load, pick };
  useEffect(() => {
    const listener = getCurrentWindow().onDragDropEvent(({ payload }) => {
      if (payload.type === "drop") handlers.current.load(payload.paths, true);
    });
    const key = (e: KeyboardEvent) => {
      if (e.ctrlKey && ["o", "k"].includes(e.key.toLowerCase())) {
        e.preventDefault();
        if (e.key.toLowerCase() === "o") handlers.current.pick();
        else input.current?.focus();
      }
      if (e.key === "Escape") Q("");
    };
    window.addEventListener("keydown", key);
    return () => {
      listener.then((f) => f());
      window.removeEventListener("keydown", key);
    };
  }, []);
  useEffect(() => {
    if (history && count && path)
      M((old) => old.map((r) => (r.path === path ? { ...r, count } : r)));
  }, [count, path]);
  const multi = [
    "Compare",
    "Visual report",
    "Merge",
    "Insert",
    "Replace pages",
    "Images to PDF",
  ].includes(op);
  const canPreview =
    (!batch &&
      [1, 2, 5, 6, 8].includes(section) &&
      ![
        "Inspect",
        "Export fields",
        "Sign with certificate",
        "Validate signatures",
        "Compare",
        "Clear notes",
        "Protect",
        "Unlock",
        "Strip metadata",
        "Attachment",
      ].includes(op)) ||
    (["Images to PDF", "Text to PDF", "HTML to PDF", "OCR"].includes(op) &&
      !batch);
  function payload(paths: string[]) {
    return {
      ...cfg,
      op,
      paths,
      marks,
      style,
      folder,
      digest: source.digest,
      text: op === "Save text" ? review : cfg.text,
      secret: op === "Sign with certificate" ? cfg.secret : "",
      cert: op === "Sign with certificate" ? cfg.cert : "",
      user: op === "Protect" ? cfg.user : "",
      owner: op === "Protect" ? cfg.owner : "",
    };
  }
  async function preview(index: number) {
    S(true);
    G([]);
    try {
      const out = await invoke<NonNullable<typeof proof> & { error?: string }>(
        "process",
        {
          job: {
            ...payload(multi ? files : [path]),
            folder: "",
            preview: index,
          },
        },
      );
      if (out.error) throw Error(out.error);
      setProof(out);
    } catch (e) {
      G([String(e)]);
      setProof(undefined);
    } finally {
      S(false);
    }
  }
  async function run(only?: string[]) {
    if ((!path && op !== "Scan page") || busy) return;
    if (section === 8 && files.length !== 2) {
      G(["Open exactly two PDFs before comparing."]);
      return;
    }
    if (
      op === "Sanitize" &&
      !(await confirm(
        "Discard interactive features and create a raster-only copy?",
      ))
    )
      return;
    if (op === "Redact" && !marks.length) {
      G(["Draw at least one mask before exporting."]);
      return;
    }
    if (op === "Scan page" && !folder) {
      G(["Choose a destination folder first."]);
      return;
    }
    if (
      op === "Office to PDF" &&
      !(await confirm(
        "Convert this trusted file with the local LibreOffice installation? Only proceed if you trust the source.",
      ))
    )
      return;
    if (
      ["Validate signatures", "Sign with certificate", "Scan page"].includes(
        op,
      ) &&
      !(await confirm(
        "Run the local DocForgeExtras Python environment you installed?",
      ))
    )
      return;
    if (op === "Edit" && marks.some((m) => m.kind === "Image" && !m.image)) {
      G(["Choose an image before placing it. Remove empty marks."]);
      return;
    }
    if (
      op === "Redact" &&
      (!marks.length ||
        !(await confirm(
          "Create a raster-only REDACTED copy from the marked regions? Check every page before sharing.",
          { kind: "warning" },
        )))
    )
      return;
    if (op === "Edit" && !marks.length) {
      G(["Place a mark on the page first."]);
      return;
    }
    const jobs = batch
      ? (only || files).map((p) => [p])
      : [op === "Scan page" ? [] : multi ? files : [path]];
    if (
      (batch || multi) &&
      !(await confirm(
        "Process " +
          (only || files).length +
          " open files in tab order? Check the list before proceeding.",
      ))
    )
      return;
    S(true);
    G([]);
    R(undefined);
    A("");
    E([]);
    J(0);
    U(false);
    stop.current = pause.current = false;
    let ok = 0,
      done = 0;
    const pending = new Set(jobs);
    function persist() {
      if (history && op !== "Scan page")
        localStorage.setItem(
          "interrupted",
          JSON.stringify(checkpoint(op, pending, batch)),
        );
    }
    persist();
    await drain(
      jobs,
      batch ? Number(cfg.workers) : 1,
      stop,
      pause,
      async (paths) => {
        try {
          const result = await invoke<Result>("process", {
            job: payload(paths),
          });
          if (result.error) throw Error(result.error);
          ok++;
          R(result);
          V(result.notes);
          if (op === "Inspect")
            try {
              C((c) => ({
                ...c,
                text: JSON.stringify(JSON.parse(result.notes).fields, null, 2),
              }));
            } catch {
              /* truncated */
            }
          const entry =
            file(paths[0] || "Scan") +
            " · " +
            op +
            " · " +
            result.seconds +
            "s";
          G((l) => [entry, ...l]);
          if (history) K((l) => [day() + " · " + entry, ...l].slice(0, 100));
        } catch (e) {
          G((l) => [file(paths[0] || "Scan") + " · " + String(e), ...l]);
          E((v) => [...v, paths[0]]);
        }
        pending.delete(paths);
        persist();
        J(++done / jobs.length);
      },
    );
    dismiss();
    if (batch)
      G((l) => [
        ok +
          " succeeded, " +
          (done - ok) +
          " failed, " +
          (jobs.length - done) +
          " skipped",
        ...l,
      ]);
    S(false);
    C((c) => ({ ...c, user: "", owner: "", secret: "" }));
  }
  function field(key: keyof typeof init, label: string, options?: string[]) {
    const value = cfg[key];
    function set(v: any) {
      const patch: any = { [key]: v };
      if (key === "mode")
        Object.assign(
          patch,
          (
            {
              Low: { dpi: 200, quality: 90 },
              Balanced: { dpi: 144, quality: 75 },
              High: { dpi: 96, quality: 50 },
            } as any
          )[v] || {},
        );
      C({ ...cfg, ...patch });
    }
    return typeof value === "boolean" ? (
      <label>
        <input
          type="checkbox"
          checked={value}
          onChange={(e) => set(e.target.checked)}
        />
        {label}
      </label>
    ) : (
      <label>
        {label}
        {options ? (
          <select value={String(value)} onChange={(e) => set(e.target.value)}>
            {options.map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        ) : key === "text" && op === "Fill" ? (
          <textarea value={value} onChange={(e) => set(e.target.value)} />
        ) : (
          <input
            type={
              typeof value === "number"
                ? "number"
                : ["user", "owner", "password", "secret"].includes(key)
                  ? "password"
                  : "text"
            }
            autoComplete="off"
            value={value}
            onChange={(e) =>
              set(typeof value === "number" ? +e.target.value : e.target.value)
            }
          />
        )}
      </label>
    );
  }
  function prop(k: keyof typeof base, label: string, opts?: string[]) {
    const v = style[k];
    function set(x: any) {
      D({
        ...style,
        [k]: x,
        ...(k === "kind" ? { alpha: x === "Highlight" ? 0.3 : 1 } : {}),
      });
    }
    return (
      <label>
        {label}
        {opts ? (
          <select value={String(v)} onChange={(e) => set(e.target.value)}>
            {opts.map((o) => (
              <option key={o}>{o}</option>
            ))}
          </select>
        ) : (
          <input
            value={String(v)}
            type={
              k === "color"
                ? "color"
                : typeof v === "number"
                  ? "number"
                  : "text"
            }
            step={["x", "y", "w", "h", "alpha"].includes(k) ? 0.05 : 1}
            onChange={(e) =>
              set(typeof v === "number" ? +e.target.value : e.target.value)
            }
          />
        )}
      </label>
    );
  }
  const filtered = recent
    .filter((r) =>
      (r.path + " " + (r.collection || ""))
        .toLowerCase()
        .includes(filter.toLowerCase()),
    )
    .sort((a, b) => Number(!!b.star) - Number(!!a.star));
  function library(full = false) {
    return (
      <>
        <div className="heading">
          <h2>Recent documents</h2>
          {full ? (
            <input
              placeholder="Search files or collections"
              value={filter}
              onChange={(e) => F(e.target.value)}
            />
          ) : (
            <button onClick={() => choose(9)}>
              View all <ChevronRight />
            </button>
          )}
        </div>
        <div className="library">
          {!filtered.length ? (
            <div className="nothing">
              <History />{" "}
              {history
                ? "Documents you open will appear here."
                : "Document history is off."}
            </div>
          ) : (
            filtered.slice(0, full ? 100 : 4).map((r) => (
              <div className="record" key={r.path}>
                <button title={r.path} onClick={() => load([r.path])}>
                  <FileText />
                  {file(r.path)}
                </button>
                <small>
                  {r.count && r.count + " pages · "}
                  {r.time}
                </small>
                {full && (
                  <input
                    aria-label="Collection"
                    placeholder="Collection"
                    value={r.collection || ""}
                    onChange={(e) =>
                      M(
                        recent.map((a) =>
                          a === r ? { ...a, collection: e.target.value } : a,
                        ),
                      )
                    }
                  />
                )}
                <button
                  title="Favorite"
                  onClick={() =>
                    M(
                      recent.map((a) =>
                        a === r ? { ...a, star: !r.star } : a,
                      ),
                    )
                  }
                >
                  <Star fill={r.star ? "currentColor" : "none"} />
                </button>
                <button
                  title="Forget"
                  onClick={() => {
                    M(recent.filter((a) => a !== r));
                    localStorage.removeItem("view:" + r.path);
                  }}
                >
                  <X />
                </button>
              </div>
            ))
          )}
        </div>
      </>
    );
  }
  return (
    <div
      className={"app " + (dark ? "dark " : "") + (collapsed ? "compact" : "")}
    >
      <aside>
        <button className="brand" onClick={() => choose(0)}>
          <img src={logo} />
          <strong>DocForge</strong>
        </button>
        {groups.map(([name], i) => {
          const Icon = icons[i];
          return (
            <div key={name} className={"nav n" + i}>
              {[1, 7].includes(i) && (
                <small>{i === 1 ? "WORKSPACE" : "MANAGE"}</small>
              )}
              <button
                title={name}
                aria-current={section === i}
                onClick={() => choose(i)}
              >
                <Icon />
                <span>{name}</span>
              </button>
            </div>
          );
        })}
        <div className="local">
          <HardDrive />
          <span>Local processing</span>
        </div>
      </aside>
      {proof && (
        <dialog
          className="proof"
          ref={(el) => {
            if (el && !el.open) el.showModal();
          }}
          onCancel={() => setProof(undefined)}
        >
          <div className="row">
            <b>Output preview</b>
            <span>
              {size(proof.before)} → {size(proof.after)}
            </span>
            <button onClick={() => setProof(undefined)} disabled={busy}>
              Close
            </button>
          </div>
          <img
            alt="Rendered export page"
            src={"data:image/png;base64," + proof.image}
          />
          <div className="row">
            <button
              disabled={busy || proof.index <= 1}
              onClick={() => preview(proof.index - 1)}
            >
              Previous
            </button>
            <span>
              {busy ? "Rendering…" : proof.index + " / " + proof.count}
            </span>
            <button
              disabled={busy || proof.index >= proof.count}
              onClick={() => preview(proof.index + 1)}
            >
              Next
            </button>
          </div>
        </dialog>
      )}
      <main>
        <header>
          <button title="Toggle navigation" onClick={() => B(!collapsed)}>
            <PanelLeftClose />
          </button>
          <b>{groups[section][0]}</b>
          <div className="find">
            <Search />
            <input
              ref={input}
              placeholder="Search tools"
              value={search}
              onChange={(e) => Q(e.target.value)}
            />
            <kbd>Ctrl K</kbd>
            {search && (
              <div className="results">
                {groups.flatMap((a, i) =>
                  a
                    .filter((s) =>
                      s.toLowerCase().includes(search.toLowerCase()),
                    )
                    .map((s, k) => (
                      <button
                        key={i + "-" + k}
                        onClick={() => choose(i, s === a[0] ? a[1] : s)}
                      >
                        {s}
                        <small>{a[0]}</small>
                      </button>
                    )),
                )}
                <button onClick={() => Q("")}>Close</button>
              </div>
            )}
          </div>
          <button title="Switch theme" onClick={() => T(!dark)}>
            {dark ? <Sun /> : <Moon />}
          </button>
          <button className="primary" disabled={busy} onClick={() => pick()}>
            <FolderOpen />
            Open files
          </button>
        </header>
        {section === 0 ? (
          <div className="scroll">
            <div className="home">
              <div className="hero">
                <div>
                  <div className="eyebrow">
                    <LockKeyhole /> PRIVATE BY DESIGN
                  </div>
                  <h1>Your document workspace</h1>
                  <p>Edit, organize and convert files on this device.</p>
                  <button className="primary" onClick={() => pick()}>
                    <Plus /> Open documents
                  </button>
                  <span>or drop files here</span>
                </div>
                <svg className="art" viewBox="0 0 320 210" aria-hidden="true">
                  <circle cx="175" cy="111" r="98" fill="#dcd7ff" />
                  <circle
                    cx="175"
                    cy="111"
                    r="83"
                    fill="none"
                    stroke="#eeeaff"
                    strokeDasharray="3 6"
                    strokeWidth="2"
                  />
                  <g transform="rotate(-13 145 104)">
                    <rect
                      x="79"
                      y="40"
                      width="117"
                      height="147"
                      rx="12"
                      fill="#9184f4"
                    />
                    <rect
                      x="93"
                      y="26"
                      width="117"
                      height="150"
                      rx="11"
                      fill="#5943d4"
                    />
                  </g>
                  <g transform="rotate(10 187 108)">
                    <rect
                      x="128"
                      y="37"
                      width="121"
                      height="154"
                      rx="12"
                      fill="#392681"
                      opacity=".12"
                    />
                    <rect
                      x="123"
                      y="30"
                      width="121"
                      height="154"
                      rx="12"
                      fill="white"
                    />
                    <rect
                      x="139"
                      y="49"
                      width="47"
                      height="10"
                      rx="4"
                      fill="#7562dc"
                    />
                    <path
                      d="M140 75h85M140 88h68M140 101h81M140 157h62"
                      stroke="#d7d4f4"
                      strokeWidth="6"
                      strokeLinecap="round"
                    />
                    <rect
                      x="140"
                      y="116"
                      width="45"
                      height="27"
                      rx="5"
                      fill="#a8ecda"
                    />
                    <path
                      d="M193 121h30M193 133h24"
                      stroke="#c2baef"
                      strokeWidth="5"
                    />
                  </g>
                  <g transform="rotate(-7 102 141)">
                    <rect
                      x="65"
                      y="118"
                      width="74"
                      height="44"
                      rx="11"
                      fill="#fa795f"
                    />
                    <text
                      x="83"
                      y="147"
                      fontSize="21"
                      fontWeight="750"
                      fill="white"
                    >
                      PDF
                    </text>
                  </g>
                  <circle cx="244" cy="141" r="21" fill="#4432b6" />
                  <path
                    d="M235 141l6 6 12-13"
                    stroke="white"
                    fill="none"
                    strokeWidth="4"
                    strokeLinecap="round"
                  />
                  <path
                    d="M46 46v24m-12-12h24m217 14v16m-8-8h16"
                    stroke="#9988fc"
                    strokeWidth="4"
                    strokeLinecap="round"
                  />
                </svg>
              </div>
              <div className="heading">
                <h2>Quick tools</h2>
                <button onClick={() => choose(2)}>
                  All PDF tools <ChevronRight />
                </button>
              </div>
              <div className="cards">
                {quick.map(([i, o, title, desc, Icon, color]) => (
                  <button key={title} onClick={() => choose(i, o)}>
                    <em className={color}>
                      <Icon />
                    </em>
                    <div>
                      <b>{title}</b>
                      <small>{desc}</small>
                    </div>
                    <ArrowUpRight />
                  </button>
                ))}
              </div>
              {recovery?.files.length ? (
                <div className="output">
                  <b>
                    Interrupted {recovery.operation} job ·{" "}
                    {recovery.files.length} files
                  </b>
                  <p>
                    Check the destination first. A worker may have finished.
                    Restore inputs and review settings before exporting again.
                  </p>
                  <button
                    onClick={() => {
                      L(recovery.files);
                      choose(
                        recovery.batch
                          ? 7
                          : groups.findIndex((a) =>
                              a.includes(recovery.operation),
                            ),
                        recovery.operation,
                      );
                      dismiss();
                    }}
                  >
                    Restore inputs
                  </button>
                  <button onClick={dismiss}>Dismiss</button>
                </div>
              ) : null}
              {library()}
            </div>
          </div>
        ) : section === 9 ? (
          <div className="scroll">
            <div className="home">
              {library(true)}
              <h2>Processing history</h2>
              {records.map((x, i) => (
                <p key={i}>{x}</p>
              ))}
            </div>
          </div>
        ) : section === 10 ? (
          <div className="scroll">
            <div className="home settings">
              <h2>Optional engines</h2>
              <p>
                LibreOffice ·{" "}
                {engines[0]
                  ? "Located"
                  : "Missing · install 64-bit LibreOffice in Program Files"}
              </p>
              <p>
                DocForgeExtras ·{" "}
                {engines[1]
                  ? "Python located · packages checked when used"
                  : "Missing · see ENGINE_SETUP.md for scanner and certificate support"}
              </p>
              <h2>Workspace preferences</h2>
              <label>
                <input
                  type="checkbox"
                  checked={dark}
                  onChange={(e) => T(e.target.checked)}
                />
                Dark appearance
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={history}
                  onChange={(e) => {
                    H(e.target.checked);
                    if (!e.target.checked) clear();
                  }}
                />
                Remember documents, bookmarks and jobs on this device
              </label>
              <button onClick={clear}>
                <Trash2 />
                Clear history
              </button>
              <h2>Export folder</h2>
              <p>{folder || "Beside the source document"}</p>
              <button onClick={directory}>
                <FolderOpen />
                Select folder
              </button>
              <button onClick={() => Y("")}>Reset</button>
              <h2>DocForge 1.2.0</h2>
              <p>Chandan Labs · B D Chandan Behera</p>
              <p>
                Ctrl O opens files. Ctrl K finds tools. Double-check output
                before use. Saving a changed copy may invalidate digital
                signatures. Use trusted files only.
              </p>
            </div>
          </div>
        ) : (
          <>
            <div className="tabs">
              {files.map((p, i) => (
                <div key={p} aria-current={!i}>
                  <button disabled={busy} title={p} onClick={() => load([p])}>
                    {file(p)}
                  </button>
                  <button
                    disabled={busy}
                    title="Close"
                    onClick={() => {
                      if (!i) {
                        if (marks.length && !window.confirm("Discard marks?"))
                          return;
                        reset();
                        C({ ...cfg, password: "" });
                        N(0);
                      }
                      L(files.filter((x) => x !== p));
                    }}
                  >
                    <X />
                  </button>
                </div>
              ))}
              <button disabled={busy} onClick={() => pick(true)}>
                <Plus />
                Add files
              </button>
            </div>
            <div className="work">
              {path ? (
                <Viewer
                  key={path}
                  {...{ path, marks, style, history }}
                  password={cfg.password}
                  active={
                    ["Edit", "Redact"].includes(op) &&
                    style.kind !== "Select" &&
                    !compare &&
                    !busy
                  }
                  update={change}
                  other={compare || (section === 8 ? files[1] : "")}
                  range={op === "Extract" ? cfg.range : ""}
                  onDigest={(digest, bytes) => setSource({ digest, bytes })}
                  onCount={N}
                  reorder={(range) => {
                    if (!busy && !marks.length) {
                      P(2);
                      O("Extract");
                      C({ ...cfg, range });
                    }
                  }}
                />
              ) : (
                <div className="empty">
                  <em className="purple">
                    <FileText />
                  </em>
                  <h2>Open a document to begin</h2>
                  <p>Drop files here or choose them from your computer.</p>
                  <button className="primary" onClick={() => pick()}>
                    <FolderOpen />
                    Browse files
                  </button>
                </div>
              )}
              <div className="options">
                <fieldset disabled={busy}>
                  <label>
                    {batch ? "Batch operation" : "Tool"}
                    <select
                      value={op}
                      onChange={(e) => choose(section, e.target.value)}
                    >
                      {groups[section].slice(1).map((o) => (
                        <option key={o}>{o}</option>
                      ))}
                    </select>
                  </label>
                  {(multi || batch) && (
                    <p>
                      <b>{files.length} files</b> ·{" "}
                      {section === 8 ? "First two tabs" : "All tabs in order"}
                    </p>
                  )}
                  {(([
                    "Validate signatures",
                    "Sign with certificate",
                    "Scan page",
                  ].includes(op) &&
                    !engines[1]) ||
                    (op === "Office to PDF" && !engines[0])) && (
                    <p>
                      Missing optional engine. Check Settings and
                      ENGINE_SETUP.md.
                    </p>
                  )}
                  {advice[op] && <p className="hint">{advice[op]}</p>}
                  {[
                    "Rotate",
                    "Extract",
                    "Split",
                    "Delete",
                    "Duplicate",
                    "Blank",
                    "Insert",
                    "Replace pages",
                    "Crop",
                    "Resize",
                    "Two up",
                    "Booklet",
                    "Remove blanks",
                    "Watermark",
                    "Background",
                    "Remove design",
                    "Page images",
                    "Extract images",
                    "Word",
                    "Excel",
                    "PowerPoint",
                    "Extract text",
                    "Replace text",
                    "Replace image",
                    "Create field",
                    "Inspect",
                    "OCR",
                  ].includes(op) && field("range", "Pages · blank for all")}
                  {op === "Rotate" &&
                    field("angle", "Degrees", ["90", "180", "270"])}
                  {op === "Split" && field("step", "Pages per file")}
                  {op === "Crop" && field("margin", "Margin (pt)")}
                  {["Booklet", "Two up", "Resize"].includes(op) && (
                    <div className="row">
                      {field("width", "Width (pt)")}
                      {field("height", "Height (pt)")}
                    </div>
                  )}
                  {op === "Compress" &&
                    field("mode", "Compression", [
                      "Lossless",
                      "Images only",
                      "Subset fonts",
                      "Low",
                      "Balanced",
                      "High",
                      "Custom",
                    ])}
                  {[
                    "OCR",
                    "Redact",
                    "Sanitize",
                    "PowerPoint",
                    "Page images",
                  ].includes(op) && field("dpi", "Render DPI")}
                  {op === "Compress" &&
                    !["Lossless", "Subset fonts"].includes(cfg.mode) && (
                      <div className="row">
                        {field("dpi", "DPI")}
                        {field("quality", "JPEG quality")}
                      </div>
                    )}
                  {["Page images", "Image format"].includes(op) && (
                    <>
                      {field("format", "Format", [
                        "PNG",
                        "JPEG",
                        "TIFF",
                        "WEBP",
                      ])}
                      {field("quality", "JPEG / WebP quality")}
                      {op === "Image format" &&
                        field("width", "Max edge (px) · 0 keeps size")}
                    </>
                  )}
                  {op === "OCR" && (
                    <>
                      {field("lang", "Language · eng, hin, ori or eng+hin")}
                      {field("auto", "Detect orientation")}
                      {field(
                        "corners",
                        "Page corners % · clockwise from top left",
                      )}
                      <small>
                        Optional x,y pairs, for example 5,4 95,8 98,96 2,94.
                        Applies to every scan before deskew. Check the preview
                        for clipped edges.
                      </small>
                      {field("deskew", "Deskew ±5° (changes image)")}
                      {field("trim", "Trim white edges (changes image)")}
                      {field("enhance", "Grayscale & contrast")}
                      {field("noise", "Median noise reduction")}
                      {field("threshold", "Threshold")}
                    </>
                  )}
                  {["Fill", "Replace text", "Attachment"].includes(op) &&
                    field(
                      "text",
                      op === "Fill"
                        ? "Field values (JSON)"
                        : op === "Attachment"
                          ? "Attachment name"
                          : "Exact run",
                    )}
                  {op === "Fill" && (
                    <button
                      onClick={async () => {
                        const f = await open({
                          filters: [{ name: "JSON", extensions: ["json"] }],
                        });
                        if (f)
                          C({
                            ...cfg,
                            text: new TextDecoder().decode(await bytes(f)),
                          });
                      }}
                    >
                      Import JSON
                    </button>
                  )}
                  {op === "Replace text" && (
                    <>
                      {field("replacement", "Replacement")}
                      {field("partial", "Match within text runs")}
                    </>
                  )}
                  {op === "Edit field" && (
                    <>
                      {field("text", "Current field name")}
                      {field("change", "Change", [
                        "Rename",
                        "Require",
                        "Optional",
                        "Read only",
                        "Editable",
                      ])}
                      {cfg.change === "Rename" &&
                        field("replacement", "New field name")}
                    </>
                  )}
                  {op === "Create field" && (
                    <>
                      {field("text", "Field name")}
                      {field("fieldType", "Type", [
                        "Text",
                        "Date",
                        "Checkbox",
                        "Radio",
                        "Dropdown",
                        "Signature",
                      ])}
                      {["Dropdown", "Radio"].includes(cfg.fieldType) &&
                        field("replacement", "Choices · separate with |")}
                      <div className="row">
                        {prop("x", "Left")}
                        {prop("y", "Top")}
                      </div>
                      <div className="row">
                        {prop("w", "Width")}
                        {prop("h", "Height")}
                      </div>
                    </>
                  )}
                  {op === "Replace image" && (
                    <>
                      {field("text", "Image resource")}
                      <button
                        onClick={async () => {
                          const image = await open({
                            filters: [
                              {
                                name: "Images",
                                extensions: ["jpg", "jpeg", "png"],
                              },
                            ],
                          });
                          if (image) D({ ...style, image });
                        }}
                      >
                        {file(style.image) || "Choose replacement"}
                      </button>
                    </>
                  )}
                  {op === "Scan page" && (
                    <button onClick={directory}>
                      <FolderOpen />
                      {folder || "Choose export folder"}
                    </button>
                  )}
                  {op === "Sign with certificate" && (
                    <>
                      <button
                        onClick={async () => {
                          const cert = await open({
                            filters: [
                              {
                                name: "Certificate",
                                extensions: ["pfx", "p12"],
                              },
                            ],
                          });
                          if (cert) C({ ...cfg, cert });
                        }}
                      >
                        {file(cfg.cert) || "Choose certificate"}
                      </button>
                      {field("secret", "Certificate password")}
                      {field("text", "Field name (optional)")}
                    </>
                  )}
                  {op === "Protect" && (
                    <>
                      {field("user", "Open password")}
                      {field("owner", "Owner password")}
                      {field("copy", "Allow copying")}
                      {field("print", "Allow printing")}
                    </>
                  )}
                  {op === "Edit" &&
                    prop("kind", "Placement", [
                      "Select",
                      "Move",
                      "Text",
                      "Image",
                      "Box",
                      "Highlight",
                      "Underline",
                      "Strike",
                      "Line",
                      "Arrow",
                      "Note",
                      "Ink",
                      "Signature",
                      "Stamp",
                    ])}
                  {op === "Background" &&
                    prop("kind", "Type", ["Fill color", "Text", "Image"])}
                  {op === "Watermark" &&
                    prop("kind", "Type", ["Text", "Image"])}
                  {["Edit", "Watermark", "Background"].includes(op) &&
                    !["Select", "Move"].includes(style.kind) && (
                      <>
                        {style.kind === "Image" ? (
                          <button
                            onClick={async () => {
                              const image = await open({
                                filters: [
                                  {
                                    name: "Images",
                                    extensions: ["jpg", "jpeg", "png"],
                                  },
                                ],
                              });
                              if (image) D({ ...style, image });
                            }}
                          >
                            <Plus />
                            {file(style.image) || "Choose image"}
                          </button>
                        ) : (
                          <>
                            {["Text", "Note", "Signature", "Stamp"].includes(
                              style.kind,
                            ) && (
                              <>
                                {op !== "Edit"
                                  ? field("text", "Text")
                                  : prop("text", "Text")}
                                {prop("font", "Font", [
                                  "Helvetica",
                                  "Helvetica-Bold",
                                  "Times-Roman",
                                  "Courier",
                                  "Times-Italic",
                                ])}
                                <div className="row">
                                  {prop("size", "Size")}
                                  {prop("align", "Align", [
                                    "Left",
                                    "Center",
                                    "Right",
                                  ])}
                                </div>
                              </>
                            )}
                            {prop("color", "Color")}
                          </>
                        )}
                        <div className="row">
                          {prop("alpha", "Opacity")}
                          {prop("angle", "Rotation")}
                        </div>
                        {op !== "Edit" && (
                          <>
                            <div className="row">
                              {prop("x", "Left")}
                              {prop("y", "Top")}
                            </div>
                            <div className="row">
                              {prop("w", "Width")}
                              {prop("h", "Height")}
                            </div>
                          </>
                        )}
                      </>
                    )}
                  {["Edit", "Redact"].includes(op) && (
                    <>
                      <div className="row">
                        <button
                          disabled={undo.length < 2}
                          onClick={() => {
                            Z([...redo, marks]);
                            W(undo.slice(0, -1));
                          }}
                        >
                          <Undo2 />
                          Undo
                        </button>
                        <button
                          disabled={!redo.length}
                          onClick={() => {
                            W([...undo, redo.at(-1)!]);
                            Z(redo.slice(0, -1));
                          }}
                        >
                          <Redo2 />
                          Redo
                        </button>
                      </div>
                      {marks.map((m, i) => (
                        <button
                          key={i}
                          onClick={() =>
                            change(marks.filter((_, k) => k !== i))
                          }
                        >
                          <X />
                          Page {m.page} · {m.kind}
                        </button>
                      ))}
                    </>
                  )}
                  {pdf(path) && source.bytes > 0 && (
                    <p>
                      {count} pages · {size(source.bytes)}
                    </p>
                  )}
                  {pdf(path) && (
                    <details open={op === "Unlock" || undefined}>
                      <summary>Encrypted source</summary>
                      {field("password", "Authorized owner password")}
                    </details>
                  )}
                  {batch && field("workers", "Parallel files", ["1", "2", "3"])}
                  {op !== "Inspect" && (
                    <details>
                      <summary>Export settings</summary>
                      {field("name", "Name · {file} and {tool}")}
                      <button onClick={directory}>
                        <FolderOpen />
                        {folder || "Source folder"}
                      </button>
                    </details>
                  )}
                  {op !== "Inspect" && (
                    <small>
                      Creates a new copy. Changes can break signatures, forms
                      and bookmarks. Encrypted input exports as unlocked unless
                      using Protect.
                    </small>
                  )}
                  {op === "Save text" && (
                    <textarea
                      aria-label="Reviewed text"
                      value={review}
                      onChange={(e) => V(e.target.value)}
                    />
                  )}
                  {canPreview && path && (
                    <button
                      style={{ width: "100%", marginTop: 10 }}
                      onClick={() => preview(1)}
                    >
                      Preview output
                    </button>
                  )}
                  <button
                    disabled={
                      (!path && op !== "Scan page") ||
                      ([
                        "Validate signatures",
                        "Sign with certificate",
                        "Scan page",
                      ].includes(op) &&
                        !engines[1]) ||
                      (op === "Office to PDF" && !engines[0])
                    }
                    className="primary run"
                    onClick={() => run()}
                  >
                    {op === "Inspect"
                      ? "Inspect document"
                      : op === "Redact"
                        ? "Confirm redaction"
                        : op === "Scan page"
                          ? "Acquire scan"
                          : op === "Validate signatures"
                            ? "Validate offline"
                            : "Export copy"}
                    <ArrowUpRight />
                  </button>
                </fieldset>
                {busy && (
                  <>
                    <progress value={progress || undefined} />
                    <p>Processing locally…</p>
                    {batch && (
                      <>
                        <button
                          onClick={() => {
                            pause.current = !paused;
                            U(!paused);
                          }}
                        >
                          {paused ? "Resume" : "Pause queue"}
                        </button>
                        <button
                          onClick={() => {
                            stop.current = true;
                          }}
                        >
                          Cancel pending
                        </button>
                      </>
                    )}
                  </>
                )}
                <div aria-live="polite">
                  {res && (
                    <div className="output">
                      <b>
                        <Check />
                        Completed
                      </b>
                      {res.paths.length > 0 && (
                        <p>
                          {size(res.before)} → {size(res.after)} ·{" "}
                          {res.before > 0 && (
                            <>
                              {Math.abs(
                                100 - (res.after / res.before) * 100,
                              ).toFixed(1)}
                              %{" "}
                              {res.after > res.before ? "larger" : "reduction"}
                            </>
                          )}
                        </p>
                      )}
                      {res.paths.map((p) => (
                        <div key={p}>
                          <small>{p}</small>
                          {pdf(p) && (
                            <button onClick={() => A(compare ? "" : p)}>
                              <Columns2 />
                              {compare ? "Close preview" : "Compare output"}
                            </button>
                          )}
                        </div>
                      ))}
                      {res.notes && (
                        <>
                          <textarea
                            aria-label="Review result"
                            value={review}
                            onChange={(e) => V(e.target.value)}
                          />
                          {op === "OCR" && (
                            <button onClick={() => choose(4, "Save text")}>
                              Save reviewed text
                            </button>
                          )}
                          {op === "Inspect" && (
                            <button
                              onClick={() => {
                                const text = cfg.text;
                                choose(5, "Fill");
                                C({ ...cfg, text });
                              }}
                            >
                              Use fields
                            </button>
                          )}
                        </>
                      )}
                    </div>
                  )}
                  {failed.length > 0 && batch && !busy && (
                    <button onClick={() => run(failed)}>
                      Retry failed files
                    </button>
                  )}
                  {log.map((v, i) => (
                    <p key={i}>{v}</p>
                  ))}
                </div>
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
