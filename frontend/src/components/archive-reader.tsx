"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Download, RotateCw, ZoomIn, ZoomOut } from "lucide-react";

/** Add-on historical_archives_viewer — reads the digitizations of a unit page by page. */
export type ReaderPage = { id: number; n: number; filename: string; kind: "image" | "pdf" | "audio" | "video" | "other"; size: number };
export type ReaderData = {
  unit: { id: number; reference_code: string; title: string; dates: string; level: string; reproduction: string };
  allow_download: boolean;
  previous: { id: number; reference_code: string; title: string } | null;
  next: { id: number; reference_code: string; title: string } | null;
  pages: ReaderPage[];
};

export function ArchiveReader({ data, fileBase, unitBase }: { data: ReaderData; fileBase: string; unitBase: string }) {
  const unitHref = (id: number) => `${unitBase}/${id}`;
  const [i, setI] = useState(0);
  const [zoom, setZoom] = useState(1);
  const [turn, setTurn] = useState(0);
  const total = data.pages.length;
  const page = data.pages[i];
  const go = useCallback(
    (d: number) => {
      setI((old) => Math.min(Math.max(old + d, 0), total - 1));
      setZoom(1);
      setTurn(0);
    },
    [total],
  );
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.key === "ArrowRight") go(1);
      if (e.key === "ArrowLeft") go(-1);
      if (e.key === "+") setZoom((z) => Math.min(z + 0.25, 4));
      if (e.key === "-") setZoom((z) => Math.max(z - 0.25, 0.5));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [go]);

  if (total === 0) return <p className="card p-6 text-center text-muted">Aucune numérisation pour cette unité.</p>;
  const src = `${fileBase}/${page.id}`;
  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2" role="toolbar" aria-label="Lecture">
        <button type="button" className="btn-secondary" onClick={() => go(-1)} disabled={i === 0} aria-label="Page précédente">
          <ChevronLeft size={16} aria-hidden />
        </button>
        <span className="text-sm" aria-live="polite">
          Page {i + 1} sur {total} · {page.filename}
        </span>
        <button type="button" className="btn-secondary" onClick={() => go(1)} disabled={i === total - 1} aria-label="Page suivante">
          <ChevronRight size={16} aria-hidden />
        </button>
        {page.kind === "image" && (
          <>
            <button type="button" className="btn-secondary" onClick={() => setZoom((z) => Math.max(z - 0.25, 0.5))} aria-label="Réduire">
              <ZoomOut size={16} aria-hidden />
            </button>
            <span className="w-12 text-center text-sm">{Math.round(zoom * 100)} %</span>
            <button type="button" className="btn-secondary" onClick={() => setZoom((z) => Math.min(z + 0.25, 4))} aria-label="Agrandir">
              <ZoomIn size={16} aria-hidden />
            </button>
            <button type="button" className="btn-secondary" onClick={() => setTurn((t) => (t + 90) % 360)} aria-label="Tourner">
              <RotateCw size={16} aria-hidden />
            </button>
          </>
        )}
        <span className="flex-1" />
        {data.allow_download && (
          <a href={src} download={page.filename} data-no-viewer className="btn-secondary inline-flex items-center gap-1 text-sm">
            <Download size={14} aria-hidden /> Télécharger
          </a>
        )}
      </div>
      <div className="card flex min-h-[60vh] items-start justify-center overflow-auto bg-neutral-100 p-2">
        {page.kind === "image" && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            key={page.id}
            src={`${src}?w=${zoom > 1.5 ? 2400 : 1600}`}
            alt={`${data.unit.reference_code}, page ${i + 1}`}
            style={{ width: `${zoom * 100}%`, maxWidth: "none", transform: `rotate(${turn}deg)` }}
            className="h-auto origin-center transition-transform"
          />
        )}
        {page.kind === "pdf" && <iframe key={page.id} src={src} title={page.filename} className="h-[75vh] w-full" />}
        {page.kind === "audio" && <audio key={page.id} src={src} controls className="mt-10 w-full max-w-xl" />}
        {page.kind === "video" && <video key={page.id} src={src} controls className="max-h-[75vh] w-full" />}
        {page.kind === "other" && <p className="p-10 text-muted">Ce format ne se lit pas dans le navigateur.</p>}
      </div>
      <ol className="flex gap-2 overflow-x-auto pb-1" aria-label="Pages">
        {data.pages.map((p, k) => (
          <li key={p.id} className="shrink-0">
            <button
              type="button"
              onClick={() => {
                setI(k);
                setZoom(1);
                setTurn(0);
              }}
              aria-current={k === i ? "page" : undefined}
              aria-label={`Page ${k + 1}`}
              className={`card flex h-24 w-20 items-center justify-center overflow-hidden p-0.5 text-xs ${k === i ? "border-primary ring-2 ring-primary" : ""}`}
            >
              {p.kind === "image" ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={`${fileBase}/${p.id}?w=160`} alt="" loading="lazy" className="max-h-full" />
              ) : (
                <span className="uppercase text-muted">{p.kind}</span>
              )}
            </button>
          </li>
        ))}
      </ol>
      <nav className="flex flex-wrap justify-between gap-2 text-sm" aria-label="Unités voisines">
        {data.previous ? (
          <Link href={unitHref(data.previous.id)} className="underline">
            ← {data.previous.reference_code} {data.previous.title}
          </Link>
        ) : (
          <span />
        )}
        {data.next && (
          <Link href={unitHref(data.next.id)} className="underline">
            {data.next.reference_code} {data.next.title} →
          </Link>
        )}
      </nav>
      {data.unit.reproduction && <p className="text-xs text-muted">Conditions de reproduction : {data.unit.reproduction}</p>}
    </div>
  );
}
