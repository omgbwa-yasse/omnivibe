"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, Download, Expand, LoaderCircle, RotateCw, X, ZoomIn, ZoomOut } from "lucide-react";

/**
 * Add-on `viewer` — opens PDF, images, videos, sounds and text files inside Omni instead of downloading them.
 *
 * It listens to clicks on file links (a `download` link, a `data-viewer` link or a file relay such as
 * /files/…, …/file?…, …/attachments/…) and reads the file through that same relay: same rights, same
 * journal, the API token never leaves the server. The content is shown from memory (a blob URL).
 * Formats that can carry code (SVG, HTML…), unknown formats and files over MAX_BYTES are downloaded as before.
 */

const MAX_BYTES = 200 * 1024 * 1024;
const FILE_PATH = /(^|\/)(files|fichier|attachments|documents|scans?)\/|\/file(\/|$)|\/(pdf|receipt|download)$/;
const NEVER = /\/(export|backup)(\/|$)|\.(zip|xlsx?|docx?|pptx?|odt|ods|csv|yaml|yml|json|xml|html?|svg|exe|msi)$/i;

type Kind = "pdf" | "image" | "video" | "audio" | "text";
type Item = { href: string; name: string };

const EXT: Record<string, Kind> = {
  pdf: "pdf",
  jpg: "image",
  jpeg: "image",
  png: "image",
  webp: "image",
  gif: "image",
  bmp: "image",
  mp4: "video",
  webm: "video",
  ogv: "video",
  mov: "video",
  mp3: "audio",
  wav: "audio",
  ogg: "audio",
  m4a: "audio",
  txt: "text",
  log: "text",
  md: "text",
};

function kindOf(type: string, name: string): Kind | null {
  const t = type.split(";")[0].trim().toLowerCase();
  if (t === "application/pdf") return "pdf";
  if (t.startsWith("image/") && t !== "image/svg+xml") return "image";
  if (t.startsWith("video/")) return "video";
  if (t.startsWith("audio/")) return "audio";
  if (t === "text/plain" || t === "text/csv") return "text";
  const ext = name.split(".").pop()?.toLowerCase() ?? "";
  // A generic type (octet-stream) falls back on the extension; a declared dangerous type never does.
  if (t && !["application/octet-stream", "binary/octet-stream", ""].includes(t)) return null;
  return EXT[ext] ?? null;
}

function linkName(a: HTMLAnchorElement): string {
  return (a.dataset.fileName || a.getAttribute("download") || a.textContent || a.pathname).trim().slice(0, 200);
}

/** A link this add-on should open: same origin, a file relay, not an export, not opted out. */
export function isViewable(a: HTMLAnchorElement): boolean {
  if (a.dataset.noViewer !== undefined || a.target === "_blank" || a.origin !== window.location.origin) return false;
  const name = linkName(a);
  if (NEVER.test(a.pathname) || NEVER.test(name)) return false;
  return a.hasAttribute("download") || a.dataset.viewer !== undefined || FILE_PATH.test(a.pathname);
}

function fileName(res: Response, fallback: string): string {
  const cd = res.headers.get("content-disposition") ?? "";
  const star = cd.match(/filename\*=UTF-8''([^;]+)/i);
  if (star) return decodeURIComponent(star[1]);
  const plain = cd.match(/filename="?([^";]+)"?/i);
  return plain ? plain[1] : fallback;
}

function saveBlob(url: string, name: string) {
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.dataset.noViewer = "";
  document.body.appendChild(a);
  a.click();
  a.remove();
}

/** Mounted once by the top bar; does nothing unless the add-on is installed for the entity. */
export function FileViewer({ enabled }: { enabled: boolean }) {
  const [items, setItems] = useState<Item[]>([]);
  const [index, setIndex] = useState(-1);

  useEffect(() => {
    if (!enabled) return;
    const onClick = (e: MouseEvent) => {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const a = (e.target as Element | null)?.closest?.("a");
      if (!(a instanceof HTMLAnchorElement) || !isViewable(a)) return;
      e.preventDefault();
      const all = [...document.querySelectorAll<HTMLAnchorElement>("main a[href]")].filter(isViewable);
      const list = (all.includes(a) ? all : [a]).map((x) => ({ href: x.href, name: linkName(x) }));
      const unique = list.filter((x, i) => list.findIndex((y) => y.href === x.href) === i);
      setItems(unique);
      setIndex(
        Math.max(
          0,
          unique.findIndex((x) => x.href === a.href),
        ),
      );
    };
    document.addEventListener("click", onClick, true);
    return () => document.removeEventListener("click", onClick, true);
  }, [enabled]);

  const close = useCallback(() => setIndex(-1), []);
  if (index < 0 || !items[index]) return null;
  return (
    <ViewerDialog
      key={items[index].href}
      item={items[index]}
      position={items.length > 1 ? `${index + 1} / ${items.length}` : ""}
      onPrev={items.length > 1 ? () => setIndex((i) => (i - 1 + items.length) % items.length) : undefined}
      onNext={items.length > 1 ? () => setIndex((i) => (i + 1) % items.length) : undefined}
      onClose={close}
    />
  );
}

type Loaded = { url: string; kind: Kind; name: string; text?: string } | { error: string };

function ViewerDialog({
  item,
  position,
  onPrev,
  onNext,
  onClose,
}: {
  item: Item;
  position: string;
  onPrev?: () => void;
  onNext?: () => void;
  onClose: () => void;
}) {
  const [file, setFile] = useState<Loaded | null>(null);
  const [zoom, setZoom] = useState(1);
  const [turn, setTurn] = useState(0);
  const [shift, setShift] = useState({ x: 0, y: 0 });
  const box = useRef<HTMLDivElement>(null);
  const closeBtn = useRef<HTMLButtonElement>(null);
  const drag = useRef<{ x: number; y: number } | null>(null);

  useEffect(() => {
    const ctrl = new AbortController();
    let url = "";
    fetch(item.href, { credentials: "same-origin", signal: ctrl.signal })
      .then(async (res) => {
        if (!res.ok)
          throw new Error(
            res.status === 403 ? "Vous n'avez pas le droit d'ouvrir ce fichier." : "Fichier introuvable.",
          );
        const name = fileName(res, item.name);
        const size = Number(res.headers.get("content-length") ?? 0);
        const kind = kindOf(res.headers.get("content-type") ?? "", name);
        if (!kind || size > MAX_BYTES) {
          ctrl.abort();
          const a = document.createElement("a");
          a.href = item.href;
          a.dataset.noViewer = "";
          document.body.appendChild(a);
          a.click();
          a.remove();
          onClose();
          return;
        }
        const blob = await res.blob();
        url = URL.createObjectURL(kind === "pdf" ? new Blob([blob], { type: "application/pdf" }) : blob);
        const text = kind === "text" ? await blob.slice(0, 2_000_000).text() : undefined;
        setFile({ url, kind, name, text });
      })
      .catch((e: Error) => {
        if (e.name !== "AbortError") setFile({ error: e.message || "Ouverture impossible." });
      });
    requestAnimationFrame(() => closeBtn.current?.focus());
    return () => {
      ctrl.abort();
      if (url) URL.revokeObjectURL(url);
    };
  }, [item, onClose]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      else if (e.key === "ArrowLeft" && onPrev && !(e.target instanceof HTMLMediaElement)) onPrev();
      else if (e.key === "ArrowRight" && onNext && !(e.target instanceof HTMLMediaElement)) onNext();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose, onPrev, onNext]);

  const ready = file && "url" in file ? file : null;
  const image = ready?.kind === "image";
  const btn =
    "inline-flex size-9 items-center justify-center rounded-md hover:bg-white/15 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white";

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`Lecteur : ${ready?.name ?? item.name}`}
      className="fixed inset-0 z-[2000] flex flex-col bg-neutral-950 text-white"
    >
      <div className="flex items-center gap-1 px-3 py-2">
        <p className="min-w-0 flex-1 truncate text-sm font-medium" title={ready?.name ?? item.name}>
          {ready?.name ?? item.name}
          {position && <span className="ms-2 text-white/60">{position}</span>}
        </p>
        {image && (
          <>
            <button
              type="button"
              className={btn}
              onClick={() => setZoom((z) => Math.max(0.2, z / 1.25))}
              aria-label="Zoom arrière"
              title="Zoom arrière"
            >
              <ZoomOut className="size-5" aria-hidden />
            </button>
            <button
              type="button"
              className="min-w-14 text-sm tabular-nums hover:underline"
              onClick={() => {
                setZoom(1);
                setShift({ x: 0, y: 0 });
              }}
              title="Taille d'origine"
            >
              {Math.round(zoom * 100)} %
            </button>
            <button
              type="button"
              className={btn}
              onClick={() => setZoom((z) => Math.min(8, z * 1.25))}
              aria-label="Zoom avant"
              title="Zoom avant"
            >
              <ZoomIn className="size-5" aria-hidden />
            </button>
            <button
              type="button"
              className={btn}
              onClick={() => setTurn((r) => (r + 90) % 360)}
              aria-label="Pivoter"
              title="Pivoter"
            >
              <RotateCw className="size-5" aria-hidden />
            </button>
          </>
        )}
        {ready && (
          <button
            type="button"
            className={btn}
            onClick={() => saveBlob(ready.url, ready.name)}
            aria-label="Télécharger"
            title="Télécharger"
          >
            <Download className="size-5" aria-hidden />
          </button>
        )}
        <button
          type="button"
          className={btn}
          onClick={() => box.current?.requestFullscreen?.()}
          aria-label="Plein écran"
          title="Plein écran"
        >
          <Expand className="size-5" aria-hidden />
        </button>
        <button
          ref={closeBtn}
          type="button"
          className={btn}
          onClick={onClose}
          aria-label="Fermer (Échap)"
          title="Fermer (Échap)"
        >
          <X className="size-5" aria-hidden />
        </button>
      </div>

      <div ref={box} className="relative flex min-h-0 flex-1 items-center justify-center overflow-hidden bg-black">
        {onPrev && (
          <button
            type="button"
            className={`${btn} absolute start-2 z-10 size-11 bg-black/40`}
            onClick={onPrev}
            aria-label="Fichier précédent"
          >
            <ChevronLeft className="size-6" aria-hidden />
          </button>
        )}
        {!file && <LoaderCircle className="size-8 animate-spin text-white/70" aria-label="Chargement" />}
        {file && "error" in file && (
          <p role="alert" className="rounded-md bg-white/10 px-4 py-3 text-sm">
            {file.error}
          </p>
        )}
        {ready?.kind === "pdf" && <iframe src={ready.url} title={ready.name} className="size-full border-0 bg-white" />}
        {ready?.kind === "video" && (
          <video src={ready.url} controls autoPlay className="max-h-full max-w-full">
            <track kind="captions" />
          </video>
        )}
        {ready?.kind === "audio" && <audio src={ready.url} controls autoPlay className="w-[min(560px,90vw)]" />}
        {ready?.kind === "text" && (
          <pre className="size-full overflow-auto bg-white p-4 text-sm whitespace-pre-wrap text-black">
            {ready.text}
          </pre>
        )}
        {image && ready && (
          // eslint-disable-next-line @next/next/no-img-element -- a blob URL, not an optimisable asset
          <img
            src={ready.url}
            alt={ready.name}
            draggable={false}
            className="max-h-full max-w-full cursor-grab select-none active:cursor-grabbing"
            style={{
              transform: `translate(${shift.x}px, ${shift.y}px) scale(${zoom}) rotate(${turn}deg)`,
              transition: "transform .08s",
            }}
            onWheel={(e) => setZoom((z) => Math.min(8, Math.max(0.2, z * (e.deltaY < 0 ? 1.15 : 1 / 1.15))))}
            onPointerDown={(e) => {
              drag.current = { x: e.clientX - shift.x, y: e.clientY - shift.y };
              e.currentTarget.setPointerCapture(e.pointerId);
            }}
            onPointerMove={(e) =>
              drag.current && setShift({ x: e.clientX - drag.current.x, y: e.clientY - drag.current.y })
            }
            onPointerUp={() => (drag.current = null)}
          />
        )}
        {onNext && (
          <button
            type="button"
            className={`${btn} absolute end-2 z-10 size-11 bg-black/40`}
            onClick={onNext}
            aria-label="Fichier suivant"
          >
            <ChevronRight className="size-6" aria-hidden />
          </button>
        )}
      </div>
    </div>
  );
}
