import { useEffect, useRef, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { getCurrentWindow } from "@tauri-apps/api/window";
import * as lib from "pdfjs-dist";
import worker from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import {
  Bookmark,
  Printer,
  Maximize,
  PanelLeft,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { base, clamp, file, Mark, pdf, movePage, orderFor } from "./model";
lib.GlobalWorkerOptions.workerSrc = worker;
function corners(
  view: { convertToViewportPoint: (x: number, y: number) => number[] },
  [x, y, r, t]: number[],
) {
  return [
    ...view.convertToViewportPoint(x, y),
    ...view.convertToViewportPoint(r, t),
  ];
}
type Doc = lib.PDFDocumentProxy;
export const bytes = (path: string) => invoke<ArrayBuffer>("read", { path });
function useDoc(
  path: string,
  password: string,
  onDigest?: (d: string, b: number) => void,
) {
  const [doc, set] = useState<Doc>(),
    [err, error] = useState("");
  useEffect(() => {
    set(undefined);
    onDigest?.("", 0);
    error("");
    if (!pdf(path)) return;
    let gone = false,
      task: lib.PDFDocumentLoadingTask;
    bytes(path)
      .then(async (data) => {
        if (gone) return;
        if (onDigest) {
          const sum = await crypto.subtle.digest("SHA-256", data);
          if (gone) return;
          onDigest(
            Array.from(new Uint8Array(sum), (b) =>
              b.toString(16).padStart(2, "0"),
            ).join(""),
            data.byteLength,
          );
        }
        task = lib.getDocument({
          data,
          password,
          enableXfa: false,
          cMapUrl: new URL("/cmaps/", window.location.href).href,
          cMapPacked: true,
          stopAtErrors: true,
          maxImageSize: 32000000,
          useSystemFonts: true,
        });
        return task.promise;
      })
      .then((d) => {
        if (!gone && d) {
          if (d.numPages > 10000) {
            task.destroy();
            error("Viewer limit is 10,000 pages");
            return;
          }
          set(d);
        }
      })
      .catch((e) => {
        if (!gone) error(String(e));
      });
    return () => {
      gone = true;
      task?.destroy();
    };
  }, [path, password]);
  return { doc, err };
}
function Photo({ path }: { path: string }) {
  const [url, set] = useState("");
  useEffect(() => {
    let u = "",
      gone = false;
    bytes(path)
      .then((data) => {
        if (!gone) set((u = URL.createObjectURL(new Blob([data]))));
      })
      .catch(() => set(""));
    return () => {
      gone = true;
      URL.revokeObjectURL(u);
    };
  }, [path]);
  return url ? <img src={url} alt={file(path)} /> : null;
}
async function destination(doc: Doc, dest: any) {
  const d = typeof dest === "string" ? await doc.getDestination(dest) : dest;
  if (d)
    return typeof d[0] === "number"
      ? d[0] + 1
      : 1 + (await doc.getPageIndex(d[0]));
  return 1;
}
function Sheet({
  doc,
  n,
  width,
  mini = false,
  query = "",
  go,
  marks = [],
  add,
  style,
  active,
  update,
}: {
  doc: Doc;
  n: number;
  width: number;
  mini?: boolean;
  query?: string;
  go?: (n: number) => void;
  marks?: Mark[];
  add?: (m: Mark) => void;
  style?: typeof base;
  active?: boolean;
  update?: (a: Mark[]) => void;
}) {
  const root = useRef<HTMLDivElement>(null),
    canvas = useRef<HTMLCanvasElement>(null),
    layer = useRef<HTMLDivElement>(null);
  const [visible, show] = useState(false),
    [ratio, setRatio] = useState(0.773),
    [scale, setScale] = useState(1),
    [failure, fail] = useState(""),
    [draft, draw] = useState<Mark>(),
    [links, setLinks] = useState<any[]>([]);
  const start = useRef<any>(null);
  useEffect(() => {
    const o = new IntersectionObserver(([e]) => show(e.isIntersecting), {
      rootMargin: "250px",
    });
    o.observe(root.current!);
    return () => o.disconnect();
  }, []);
  useEffect(() => {
    if (!visible) return;
    let dead = false,
      render: lib.RenderTask | undefined,
      tl: lib.TextLayer | undefined;
    const c = canvas.current!,
      l = layer.current!;
    doc
      .getPage(n)
      .then(async (p) => {
        if (dead) return;
        const natural = p.getViewport({ scale: 1 }),
          s = width / natural.width,
          v = p.getViewport({ scale: s });
        setRatio(v.width / v.height);
        setScale(s);
        const d = mini
          ? 1
          : Math.min(2, Math.sqrt(6000000 / (v.width * v.height)));
        c.width = v.width * d;
        c.height = v.height * d;
        render = p.render({
          canvas: c,
          viewport: v,
          transform: [d, 0, 0, d, 0, 0],
          annotationMode: lib.AnnotationMode.ENABLE,
        });
        await render.promise;
        if (dead || mini) return;
        l.style.setProperty("--total-scale-factor", String(s));
        tl = new lib.TextLayer({
          textContentSource: p.streamTextContent(),
          container: l,
          viewport: v,
        });
        await tl.render();
        if (dead) return;
        if (query)
          tl.textDivs.forEach((el) => {
            if (el.textContent?.toLowerCase().includes(query.toLowerCase()))
              el.style.background = "#fbbf2480";
          });
        const perms = await doc.getPermissions();
        if (perms && !perms.has(lib.PermissionFlag.COPY))
          l.style.userSelect = "none";
        const annotations = await p.getAnnotations();
        if (!dead)
          setLinks(
            annotations
              .filter((a) => a.dest || a.url || a.subtype === "Text")
              .map((a) => ({
                ...a,
                box: corners(v, a.rect),
              })),
          );
      })
      .catch((e) => {
        if (!dead) fail(String(e));
      });
    return () => {
      dead = true;
      render?.cancel();
      tl?.cancel();
      l?.replaceChildren();
      c.width = 0;
      c.height = 0;
    };
  }, [visible, n, doc, width, mini, query]);
  function point(e: React.PointerEvent) {
    const b = root.current!.getBoundingClientRect();
    return [
      clamp((e.clientX - b.left) / b.width),
      clamp((e.clientY - b.top) / b.height),
    ];
  }
  function down(e: React.PointerEvent) {
    if (!style || !active || !add) return;
    const [x, y] = point(e),
      idx = Number(
        (e.target as HTMLElement)
          .closest("[data-mark]")
          ?.getAttribute("data-mark") ?? -1,
      );
    if (style.kind === "Move" && idx < 0) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    start.current = {
      x,
      y,
      idx: style.kind === "Move" ? idx : -1,
      resize: (e.target as HTMLElement).tagName === "I",
      pts: [[x, y]],
    };
    draw(
      style.kind === "Move"
        ? marks[idx]
        : { ...style, page: n, x, y, w: 0, h: 0 },
    );
  }
  function move(e: React.PointerEvent) {
    const a = start.current;
    if (!a || !style) return;
    const [x, y] = point(e);
    if (a.idx >= 0) {
      const m = marks[a.idx];
      draw(
        a.resize
          ? {
              ...m,
              w: clamp(x - m.x, 0.001, 1 - m.x),
              h: clamp(y - m.y, 0.001, 1 - m.y),
            }
          : {
              ...m,
              x: clamp(m.x + x - a.x, 0, 1 - m.w),
              y: clamp(m.y + y - a.y, 0, 1 - m.h),
            },
      );
      return;
    }
    if (style.kind === "Ink") a.pts.push([x, y]);
    const xs = a.pts.map((p: number[]) => p[0]).concat(x),
      ys = a.pts.map((p: number[]) => p[1]).concat(y);
    const l = Math.min(...xs),
      t = Math.min(...ys),
      w = Math.max(...xs) - l,
      h = Math.max(...ys) - t;
    draw({
      ...style,
      page: n,
      x: l,
      y: t,
      w,
      h,
      points: a.pts.map(([px, py]: number[]) => [
        (px - l) / (w || 1),
        (py - t) / (h || 1),
      ]),
    });
  }
  function up() {
    if (start.current && draft && draft.w > 0.001 && draft.h > 0.001) {
      const idx = start.current.idx;
      if (idx >= 0) update?.(marks.map((m, i) => (i === idx ? draft : m)));
      else add?.(draft);
    }
    draw(undefined);
    start.current = null;
  }
  return (
    <div
      className="sheet"
      data-page={n}
      ref={root}
      style={{
        width,
        aspectRatio: ratio,
        touchAction: active ? "none" : undefined,
        cursor: active ? "crosshair" : "",
      }}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={() => {
        start.current = null;
        draw(undefined);
      }}
    >
      <canvas ref={canvas} />
      <div
        ref={layer}
        className="textLayer"
        style={{ pointerEvents: active ? "none" : "auto" }}
      />
      {failure && <small>{failure}</small>}
      {!active &&
        links.map(({ box: [a, b, c, d], dest, url, contentsObj }, i) => (
          <button
            className="link"
            key={i}
            title={url || contentsObj?.str || "Go to page"}
            style={{
              left: Math.min(a, c),
              top: Math.min(b, d),
              width: Math.abs(c - a),
              height: Math.abs(d - b),
            }}
            onClick={() => {
              if (dest) destination(doc, dest).then(go);
              else if (url) navigator.clipboard.writeText(url);
              else alert(contentsObj?.str);
            }}
          />
        ))}
      {[...marks, ...(draft ? [draft] : [])].map(
        (m, i) =>
          m.page === n &&
          !(draft && start.current?.idx === i) && (
            <div
              data-mark={i}
              key={i}
              className={"mark " + m.kind}
              style={{
                left: m.x * 100 + "%",
                top: m.y * 100 + "%",
                width: m.w * 100 + "%",
                height: m.h * 100 + "%",
                fontSize: m.size * scale,
                color: m.color,
                fontFamily: m.font === "Helvetica" ? "Arial" : m.font,
                textAlign: m.align.toLowerCase() as any,
                opacity: m.alpha,
                transform: "rotate(" + -m.angle + "deg)",
                pointerEvents:
                  active && style?.kind === "Move" ? "auto" : "none",
              }}
            >
              {m.kind === "Image" ? (
                <Photo path={m.image} />
              ) : m.kind === "Ink" ? (
                <svg
                  width="100%"
                  height="100%"
                  viewBox="0 0 1 1"
                  preserveAspectRatio="none"
                >
                  <polyline
                    fill="none"
                    stroke={m.color}
                    strokeWidth="2"
                    vectorEffect="non-scaling-stroke"
                    points={m.points.map((p) => p.join(",")).join(" ")}
                  />
                </svg>
              ) : ["Text", "Note", "Stamp", "Signature"].includes(m.kind) ? (
                m.text
              ) : null}
              {style?.kind === "Move" && <i />}
            </div>
          ),
      )}
    </div>
  );
}
export function Viewer({
  path,
  other = "",
  password,
  marks,
  update,
  style,
  active,
  history,
  onCount,
  onDigest,
  reorder,
  range,
}: {
  path: string;
  other?: string;
  password: string;
  marks: Mark[];
  update: (m: Mark[]) => void;
  style: typeof base;
  active: boolean;
  history: boolean;
  onDigest: (d: string, b: number) => void;
  onCount: (n: number) => void;
  range: string;
  reorder: (s: string) => void;
}) {
  const { doc, err } = useDoc(path, password, onDigest),
    second = useDoc(other, password);
  const [n, set] = useState(1),
    [zoom, Z] = useState(1),
    [mode, M] = useState("Single"),
    [bar, B] = useState(true),
    [query, Q] = useState(""),
    [tab, T] = useState("Pages"),
    [outline, O] = useState<any[]>([]),
    [books, A] = useState<number[]>([]),
    [width, W] = useState(480),
    [fit, F] = useState(false),
    [hits, H] = useState<number[]>([]),
    [reading, setReading] = useState(false),
    [busy, S] = useState(false);
  useEffect(() => {
    function escape(e: KeyboardEvent) {
      if (e.key === "Escape" && reading)
        getCurrentWindow()
          .setFullscreen(false)
          .then(() => setReading(false));
    }
    window.addEventListener("keydown", escape);
    return () => {
      window.removeEventListener("keydown", escape);
      if (reading) getCurrentWindow().setFullscreen(false);
    };
  }, [reading]);
  const body = useRef<HTMLDivElement>(null),
    side = useRef<HTMLDivElement>(null);
  const drag = useRef<number>(0);
  const key = "view:" + path,
    count = doc?.numPages || 1;
  useEffect(() => {
    if (!doc) return;
    onCount(count);
    const saved = JSON.parse(
      history ? localStorage.getItem(key) || "{}" : "{}",
    );
    set(clamp(saved.n || 1, 1, count));
    A(saved.books || []);
    doc.getOutline().then((x) => O(x || []));
    const ob = new ResizeObserver(([e]) => W(e.contentRect.width));
    if (body.current) ob.observe(body.current);
    return () => ob.disconnect();
  }, [doc]);
  useEffect(() => {
    if (doc && history) localStorage.setItem(key, JSON.stringify({ n, books }));
    side.current
      ?.querySelector("[aria-current=true]")
      ?.scrollIntoView({ block: "nearest" });
  }, [n, books]);
  useEffect(() => {
    let stop = false;
    H([]);
    if (query && doc) {
      const timer = setTimeout(async () => {
        const results = [];
        for (let i = 1; i <= count && !stop; i++) {
          const p = await doc.getPage(i);
          if (
            (await p.getTextContent()).items.some(
              (v) =>
                "str" in v && v.str.toLowerCase().includes(query.toLowerCase()),
            )
          )
            results.push(i);
        }
        if (!stop) H(results);
      }, 300);
      return () => {
        stop = true;
        clearTimeout(timer);
      };
    }
  }, [query, doc]);
  if (!pdf(path))
    return (
      <div className="photo">
        <Photo path={path} />
        <p>{file(path)}</p>
      </div>
    );
  if (!doc) return <div className="empty">{err || "Opening document…"}</div>;
  function go(i: number) {
    const v = clamp(i, 1, count);
    set(v);
    if (mode === "Continuous")
      body.current
        ?.querySelector('[data-page="' + v + '"]')
        ?.scrollIntoView({ block: "start" });
  }
  const sequence = orderFor(range, count);
  const pages = Array.from({ length: count }, (_, i) => i + 1),
    pair = !!other || mode === "Pair";
  const w = Math.max(
    80,
    Math.floor(
      Math.min(
        (width - 44) / (pair ? 2 : 1),
        fit ? (body.current?.clientHeight || 650) * 0.68 : 2000,
      ) * zoom,
    ),
  );
  const toc = (items: any[]): React.ReactNode =>
    items.map((it, i) => (
      <div key={i}>
        <button onClick={() => destination(doc, it.dest).then(go)}>
          {it.title}
        </button>
        {toc(it.items || [])}
      </div>
    ));
  async function markMatches() {
    if (!doc || !query) return;
    const result: Mark[] = [];
    S(true);
    try {
      for (const i of hits) {
        const page = await doc.getPage(i),
          view = page.getViewport({ scale: 1 });
        for (const item of (await page.getTextContent()).items) {
          if (
            !("str" in item) ||
            !item.str.toLowerCase().includes(query.toLowerCase())
          )
            continue;
          const [a, b, c, d, x, y] = item.transform;
          if (page.rotate || b || c || a <= 0 || d <= 0)
            throw Error("Use manual rectangles on rotated or transformed text");
          const bounds = corners(view, [
            x - 3,
            y - item.height * 0.4 - 2,
            x + item.width + 3,
            y + item.height * 1.2 + 2,
          ]);
          const l = clamp(bounds[0] / view.width),
            t = clamp(bounds[3] / view.height);
          result.push({
            ...base,
            kind: "Redact",
            page: i,
            x: l,
            y: t,
            w: clamp(bounds[2] / view.width) - l,
            h: clamp(bounds[1] / view.height) - t,
          });
        }
      }
      if (
        result.length &&
        window.confirm(
          "Add " +
            result.length +
            " whole text run masks? Review margins and check all pages for missed matches.",
        )
      )
        update([...marks, ...result]);
    } catch (e) {
      alert(String(e));
    } finally {
      S(false);
    }
  }
  async function print() {
    if (!doc) return;
    S(true);
    const target = document.createElement("div");
    target.id = "print";
    document.body.appendChild(target);
    try {
      const perms = await doc.getPermissions();
      if (perms && !perms.has(lib.PermissionFlag.PRINT))
        throw Error("Printing restricted");
      let totalPixels = 0;
      if (count > 40) throw Error("Extract up to 40 pages first");
      for (const i of pages) {
        const p = await doc.getPage(i);
        const v = p.getViewport({ scale: 1.5 });
        totalPixels += v.width * v.height;
        if (totalPixels > 64000000 || v.width * v.height > 4000000)
          throw Error("Print page too large");
        const c = document.createElement("canvas");
        c.width = v.width;
        c.height = v.height;
        target.append(c);
        await p.render({ canvas: c, viewport: v }).promise;
      }
      window.print();
    } catch (e) {
      alert(String(e));
    } finally {
      target.remove();
      S(false);
    }
  }
  return (
    <div className={reading ? "viewer reading" : "viewer"}>
      <div className="tools">
        <button title="Sidebar" onClick={() => B(!bar)}>
          <PanelLeft />
        </button>
        <button title="Previous" onClick={() => go(n - 1)}>
          <ChevronLeft />
        </button>
        <input
          aria-label="Page"
          type="number"
          value={n}
          onChange={(e) => go(+e.target.value)}
        />{" "}
        / {count}
        <button title="Next" onClick={() => go(n + 1)}>
          <ChevronRight />
        </button>
        <select
          aria-label="Layout"
          value={mode}
          onChange={(e) => M(e.target.value)}
        >
          {["Single", "Pair", "Continuous"].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <button onClick={() => Z(clamp(zoom - 0.2, 0.4, 4))}>−</button>
        <button
          onClick={() => {
            F(!fit);
            Z(1);
          }}
        >
          {fit ? "Fit width" : "Fit page"}
        </button>
        <button onClick={() => Z(clamp(zoom + 0.2, 0.4, 4))}>+</button>
        <input
          aria-label="Search PDF"
          placeholder="Find text"
          value={query}
          onChange={(e) => Q(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && hits.length)
              go(hits.find((i) => i > n) || hits[0]);
          }}
        />
        {query && (
          <button
            onClick={() =>
              hits.length && go(hits.find((i) => i > n) || hits[0])
            }
          >
            {hits.length} pages
          </button>
        )}
        {style.kind === "Redact" && hits.length > 0 && (
          <button disabled={busy} onClick={markMatches}>
            Mask matching runs
          </button>
        )}
        <button
          title="Bookmark"
          onClick={() =>
            A(books.includes(n) ? books.filter((i) => i !== n) : [...books, n])
          }
        >
          <Bookmark fill={books.includes(n) ? "currentColor" : "none"} />
        </button>
        <button title="Print source" disabled={busy} onClick={print}>
          <Printer />
        </button>
        <button
          title="Toggle fullscreen"
          onClick={async () => {
            const win = getCurrentWindow();
            await win.setFullscreen(!reading);
            setReading(!reading);
          }}
        >
          <Maximize />
        </button>
      </div>
      <div className="desk">
        {bar && (
          <div className="thumbs" ref={side}>
            <select
              aria-label="Navigation"
              value={tab}
              onChange={(e) => T(e.target.value)}
            >
              <option>Pages</option>
              <option>Bookmarks</option>
              <option>Contents</option>
            </select>
            {tab === "Contents"
              ? toc(outline)
              : (tab === "Pages" ? sequence : books).map((i) => (
                  <button
                    key={i}
                    onPointerDown={() => {
                      if (tab === "Pages") drag.current = i;
                    }}
                    onPointerUp={() => {
                      const from = drag.current;
                      drag.current = 0;
                      if (from && from !== i && tab === "Pages")
                        reorder(movePage(sequence, from, i).join(","));
                    }}
                    onPointerCancel={() => (drag.current = 0)}
                    onKeyDown={(e) => {
                      if (
                        e.altKey &&
                        tab === "Pages" &&
                        ["ArrowUp", "ArrowDown"].includes(e.key)
                      ) {
                        e.preventDefault();
                        const target =
                          sequence[
                            sequence.indexOf(i) + (e.key === "ArrowUp" ? -1 : 1)
                          ];
                        if (target)
                          reorder(movePage(sequence, i, target).join(","));
                      }
                    }}
                    title="Drag or Alt + Up/Down to reorder"
                    draggable={false}
                    aria-current={n === i}
                    onClick={() => go(i)}
                  >
                    <Sheet doc={doc} n={i} width={75} mini />
                    {i}
                  </button>
                ))}
          </div>
        )}
        <div
          className="paper"
          ref={body}
          onScroll={(e) => {
            if (mode === "Continuous") {
              const el = e.currentTarget;
              const r = el.getBoundingClientRect();
              const p = document
                .elementFromPoint(r.left + r.width / 2, r.top + 50)
                ?.closest<HTMLElement>("[data-page]");
              if (p) set(+p.dataset.page!);
            }
          }}
        >
          {(mode === "Continuous" ? pages : [n]).map((i) => (
            <div className="spread" key={i}>
              <Sheet
                doc={doc}
                n={i}
                width={w}
                query={query}
                go={go}
                marks={marks}
                add={(m) => update([...marks, m])}
                style={style}
                active={active}
                update={update}
              />
              {other ? (
                second.doc && i <= second.doc.numPages ? (
                  <Sheet doc={second.doc} n={i} width={w} />
                ) : (
                  <p>{second.err || "No matching page"}</p>
                )
              ) : (
                pair &&
                i < count && (
                  <Sheet
                    doc={doc}
                    n={i + 1}
                    width={w}
                    go={go}
                    marks={marks}
                    add={(m) => update([...marks, m])}
                    style={style}
                    active={active}
                    update={update}
                  />
                )
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
