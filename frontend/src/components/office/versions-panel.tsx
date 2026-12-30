"use client";

import { RotateCcw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { useT } from "@/i18n/client";

import { call } from "./api";
import { dateText, fill, wordsOf } from "./text";
import type { VersionCard } from "./types";

type Change = { op: "same" | "add" | "del"; text: string } | { op: "skip"; count: number };

export function VersionsPanel({
  id,
  canEdit,
  beforeSave,
  onRestored,
  onError,
}: {
  id: number;
  canEdit: boolean;
  /** Everything typed must be saved before a version is named or compared. */
  beforeSave: () => Promise<void>;
  onRestored: () => void;
  onError: (e: unknown) => void;
}) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const [rows, setRows] = useState<VersionCard[] | null>(null);
  const [name, setName] = useState("");
  const [shown, setShown] = useState<{ number: number; changes: Change[] } | null>(null);
  const load = useCallback(
    () =>
      call<{ versions: VersionCard[] }>("GET", `doc/${id}/versions`)
        .then((r) => setRows(r.versions))
        .catch(onError),
    [id, onError],
  );
  useEffect(() => void load(), [load]);
  const reasons = { auto: w.auto, named: w.named, import: w.import, restore: w.restored };
  return (
    <div className="grid gap-3">
      {canEdit && (
        <form
          className="flex gap-2"
          onSubmit={async (e) => {
            e.preventDefault();
            try {
              await beforeSave();
              await call("POST", `doc/${id}/versions`, { label: name });
              setName("");
              await load();
            } catch (err) {
              onError(err);
            }
          }}
        >
          <input
            className="input"
            maxLength={150}
            aria-label={w.versionName}
            placeholder={w.nameVersion}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <button className="btn-primary" disabled={!name.trim()}>
            {w.save}
          </button>
        </form>
      )}
      {rows?.length === 0 && <p className="text-sm text-muted">{w.noVersions}</p>}
      <ol className="grid gap-2">
        {rows?.map((v) => (
          <li
            key={v.id}
            className={`rounded-md border p-3 ${shown?.number === v.number ? "border-brand" : "border-line"}`}
          >
            <button
              type="button"
              aria-expanded={shown?.number === v.number}
              className="grid w-full text-start"
              onClick={async () => {
                if (shown?.number === v.number) return setShown(null);
                try {
                  await beforeSave();
                  const r = await call<{ changes: Change[] }>("GET", `doc/${id}/versions/${v.number}`);
                  setShown({ number: v.number, changes: r.changes });
                } catch (err) {
                  onError(err);
                }
              }}
            >
              <span className="font-medium">{v.label || `${w.versions.replace(/s$/, "")} ${v.number}`}</span>
              <span className="text-xs text-muted">
                {dateText(v.at, locale)} · {reasons[v.reason]}
                {v.by ? ` · ${v.by.name}` : ""}
              </span>
            </button>
            {shown?.number === v.number && (
              <div className="mt-2 grid gap-2">
                <p className="text-xs font-semibold text-muted">{w.compare}</p>
                <Changes rows={shown.changes} />
                {canEdit && (
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={async () => {
                      if (!window.confirm(fill(w.restoreAsk, { n: v.number }))) return;
                      try {
                        await beforeSave();
                        await call("POST", `doc/${id}/versions/${v.number}`);
                        onRestored();
                      } catch (err) {
                        onError(err);
                      }
                    }}
                  >
                    <RotateCcw className="size-4" aria-hidden />
                    {w.restore}
                  </button>
                )}
              </div>
            )}
          </li>
        ))}
      </ol>
    </div>
  );
}

function Changes({ rows }: { rows: Change[] }) {
  const { locale } = useT();
  const w = wordsOf(locale);
  if (!rows.some((r) => r.op === "add" || r.op === "del")) return <p className="text-sm text-muted">{w.same}</p>;
  return (
    <div className="max-h-80 overflow-auto rounded border border-line text-sm">
      {rows.map((r, i) =>
        r.op === "skip" ? (
          <p key={i} className="px-2 py-0.5 text-xs text-muted">
            … {fill(w.hidden, { n: r.count })}
          </p>
        ) : (
          <p
            key={i}
            className={`px-2 py-0.5 break-words whitespace-pre-wrap ${
              r.op === "add"
                ? "bg-success-subtle text-success-text"
                : r.op === "del"
                  ? "bg-danger-subtle text-danger-text line-through"
                  : ""
            }`}
          >
            <span className="sr-only">{r.op === "add" ? "+ " : r.op === "del" ? "− " : ""}</span>
            {r.text || "\u00a0"}
          </p>
        ),
      )}
    </div>
  );
}
