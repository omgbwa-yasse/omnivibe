"use client";

import { ChevronDown, ChevronUp } from "lucide-react";
import { useRef, useState } from "react";

export type Release = { version: string; date: string; changes: { title: string; items: string[] }[] };

/** History of an application, latest first. The panel fills the height it is given (that of the page content);
 *  the arrows, always in view at the bottom, go from one release to the next. */
export function Changelog({ releases, version, en }: { releases: Release[]; version: string; en: boolean }) {
  const [at, setAt] = useState(0);
  const list = useRef<HTMLOListElement>(null);
  const T = (fr: string, enText: string) => (en ? enText : fr);

  const go = (index: number) => {
    setAt(index);
    const box = list.current;
    const target = box?.children[index] as HTMLElement | undefined;
    // Moves the panel only, never the page.
    if (box && target) box.scrollTo({ top: target.offsetTop - box.offsetTop - 20, behavior: "smooth" });
  };

  const arrow = "btn-secondary grid size-9 place-items-center p-0 disabled:opacity-40";
  return (
    <div className="card flex h-full flex-col text-sm">
      <ol ref={list} tabIndex={0} className="min-h-0 flex-1 space-y-6 overflow-y-auto p-5">
        {releases.map((r, i) => (
          <li
            key={`${r.version}-${i}`}
            aria-current={i === at ? "true" : undefined}
            className={`border-s-2 ps-3 ${i === at ? "border-brand" : "border-line"}`}
          >
            <p className="font-semibold">{r.version ? `Version ${r.version}` : T("Évolution", "Change")}</p>
            {r.date && (
              <p className="text-xs text-muted">
                {new Date(`${r.date}T00:00:00Z`).toLocaleDateString(en ? "en-GB" : "fr-FR", {
                  dateStyle: "long",
                  timeZone: "UTC",
                })}
              </p>
            )}
            {r.changes.map((c, j) => (
              <div key={j} className="mt-3">
                {c.title && <p className="font-medium">{c.title}</p>}
                <ul className="mt-1 list-disc space-y-1.5 ps-4">
                  {c.items.map((item, k) => (
                    <li key={k} className="break-words">
                      {item}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </li>
        ))}
        {!releases.length && (
          <li className="border-s-2 border-line ps-3">
            <p className="font-semibold">Version {version}</p>
            <p className="mt-1 text-muted">
              {T(
                "Version actuelle. Aucune évolution publiée pour le moment.",
                "Current version. No change published yet.",
              )}
            </p>
          </li>
        )}
      </ol>
      {releases.length > 1 && (
        <div className="sticky bottom-0 flex items-center gap-2 rounded-b-md border-t border-line bg-surface px-3 py-2">
          <button
            type="button"
            className={arrow}
            disabled={at === 0}
            aria-label={T("Évolution plus récente", "Newer release")}
            title={T("Évolution plus récente", "Newer release")}
            onClick={() => go(at - 1)}
          >
            <ChevronUp className="size-4" aria-hidden />
          </button>
          <button
            type="button"
            className={arrow}
            disabled={at === releases.length - 1}
            aria-label={T("Évolution plus ancienne", "Older release")}
            title={T("Évolution plus ancienne", "Older release")}
            onClick={() => go(at + 1)}
          >
            <ChevronDown className="size-4" aria-hidden />
          </button>
          <span aria-live="polite" className="text-xs text-muted tabular-nums">
            {at + 1} / {releases.length}
          </span>
        </div>
      )}
    </div>
  );
}
