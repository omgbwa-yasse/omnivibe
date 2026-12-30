"use client";

import { Check, TriangleAlert, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useId, useState } from "react";

import { useT } from "@/i18n/client";

import { call, OfficeError } from "./api";
import { Dialog } from "./dialog";
import { fill, wordsOf } from "./text";

type Node = { id: number; code: string; title: string; depth: number };
type Options = { ready: boolean; nodes: Node[]; format: Format; keep_source: boolean; node_id: number | null };
type Format = "pdfa" | "tiff" | "original";
type Result = { id: number; name: string; ok: boolean; message: string; href: string; lost: string };

/** Add-on office_archives: files one document, or everything in a folder, in the archives (module 14). */
export function ArchiveDialog({
  target,
  entity,
  before,
  onFiled,
  onClose,
}: {
  target: { doc: number } | { folder: number };
  entity: number;
  /** Saves what is being typed before the copy is made. */
  before?: () => Promise<unknown>;
  onFiled: () => void;
  onClose: () => void;
}) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const ids = useId();
  const [options, setOptions] = useState<Options | null>(null);
  const [node, setNode] = useState("");
  const [format, setFormat] = useState<Format>("pdfa");
  const [keep, setKeep] = useState(false);
  const [secret, setSecret] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [results, setResults] = useState<Result[] | null>(null);
  const url = `archive?entity=${entity}`;

  useEffect(() => {
    let off = false;
    call<Options>("GET", url).then(
      (o) => {
        if (off) return; // a late answer must not undo the choices already made
        setOptions(o);
        setFormat(o.format);
        setKeep(o.keep_source);
        setNode(o.nodes.some((n) => n.id === o.node_id) ? String(o.node_id) : "");
      },
      (e: unknown) => off || setError(e instanceof OfficeError && e.message ? e.message : w.network),
    );
    return () => {
      off = true;
    };
  }, [url, w.network]);

  async function send() {
    setBusy(true);
    setError("");
    try {
      await before?.();
      const r = await call<{ results: Result[] }>("POST", url, {
        ...("doc" in target ? { documents: [target.doc] } : { folder_id: target.folder }),
        node_id: Number(node),
        format,
        keep_source: keep,
        confidential: secret,
      });
      setResults(r.results);
      if (r.results.some((x) => x.ok)) onFiled();
    } catch (e) {
      setError(e instanceof OfficeError && e.message ? e.message : w.network);
    } finally {
      setBusy(false);
    }
  }

  const formats: { id: Format; label: string; hint: string }[] = [
    { id: "pdfa", label: "PDF/A", hint: w.pdfaHint },
    { id: "tiff", label: "TIFF", hint: w.tiffHint },
    { id: "original", label: w.asIs, hint: w.asIsHint },
  ];
  const done = results?.filter((r) => r.ok).length ?? 0;

  return (
    <Dialog title={"doc" in target ? w.archiveDoc : w.archiveFolder} closeLabel={w.close} onClose={onClose}>
      {error && (
        <p role="alert" className="mb-3 rounded-md bg-danger-subtle px-3 py-2 text-sm text-danger-text">
          {error}
        </p>
      )}
      {results ? (
        <>
          <p role="status" className="mb-3 font-medium">
            {fill(w.archivedCount, { a: done, b: results.length })}
          </p>
          <ul className="divide-y divide-line">
            {results.map((r) => (
              <li key={r.id} className="flex items-start gap-2 py-2">
                {r.ok ? (
                  <Check
                    className="mt-0.5 size-4 shrink-0 text-green-700 dark:text-green-400"
                    aria-label={w.archived}
                  />
                ) : (
                  <X className="mt-0.5 size-4 shrink-0 text-danger-text" aria-label={w.notArchived} />
                )}
                <span className="min-w-0 flex-1">
                  <span className="block truncate">{r.name}</span>
                  {r.message && <span className="block text-sm text-danger-text">{r.message}</span>}
                  {r.lost && (
                    <span className="flex items-start gap-1 text-sm text-warning-text">
                      <TriangleAlert className="mt-0.5 size-3.5 shrink-0" aria-hidden />
                      {fill(w.lostSigns, { n: r.lost })}
                    </span>
                  )}
                </span>
                {r.href && (
                  <Link href={r.href} className="shrink-0 text-sm text-brand hover:underline">
                    {w.seeArchive}
                  </Link>
                )}
              </li>
            ))}
          </ul>
          <button type="button" className="btn-primary mt-4" onClick={onClose}>
            {w.close}
          </button>
        </>
      ) : !options ? (
        !error && <p className="text-muted">{w.loading}</p>
      ) : !options.ready ? (
        <p>
          {w.archivesNotReady}{" "}
          <Link href="/archives" className="text-brand underline">
            {w.openArchives}
          </Link>
        </p>
      ) : (
        <form
          className="grid gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            void send();
          }}
        >
          <div>
            <label htmlFor={`${ids}n`} className="mb-1 block text-sm font-medium">
              {w.heading}
            </label>
            <select id={`${ids}n`} className="input" required value={node} onChange={(e) => setNode(e.target.value)}>
              <option value="">{w.chooseHeading}</option>
              {options.nodes.map((n) => (
                <option key={n.id} value={n.id}>
                  {`${"\u00a0\u00a0\u00a0".repeat(n.depth)}${n.code} ${n.title}`}
                </option>
              ))}
            </select>
          </div>
          <fieldset>
            <legend className="mb-1 text-sm font-medium">{w.format}</legend>
            <div className="grid gap-2">
              {formats.map((f) => (
                <label
                  key={f.id}
                  className="flex items-start gap-2 rounded-md border border-line px-3 py-2 has-checked:border-brand has-checked:bg-brand-subtle"
                >
                  <input
                    type="radio"
                    name={`${ids}f`}
                    className="mt-1"
                    checked={format === f.id}
                    onChange={() => setFormat(f.id)}
                  />
                  <span>
                    <span className="block font-medium">{f.label}</span>
                    <span className="block text-sm text-muted">{f.hint}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          {format !== "original" && (
            <label className="flex items-start gap-2">
              <input type="checkbox" className="mt-1" checked={keep} onChange={(e) => setKeep(e.target.checked)} />
              {w.keepSource}
            </label>
          )}
          <label className="flex items-start gap-2">
            <input type="checkbox" className="mt-1" checked={secret} onChange={(e) => setSecret(e.target.checked)} />
            {w.confidential}
          </label>
          <button className="btn-primary justify-self-start" disabled={busy}>
            {busy ? w.archiving : w.archive}
          </button>
        </form>
      )}
    </Dialog>
  );
}
