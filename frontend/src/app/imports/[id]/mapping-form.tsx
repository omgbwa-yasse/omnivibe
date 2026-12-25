"use client";

import Link from "next/link";
import { useActionState, useState } from "react";
import { FlaskConical, Import } from "lucide-react";

import { FormAlert } from "@/components/form";
import { useT } from "@/i18n/client";
import type { ImportJobRow } from "@/lib/api";

import { runImport, type RunState } from "../actions";

/** Step 2 (columns) and step 3 (simulate, then import). The simulation changes nothing. */
export function MappingForm({ job }: { job: ImportJobRow }) {
  const { t } = useT();
  const [mapping, setMapping] = useState<Record<string, string>>(() =>
    Object.fromEntries(Object.entries(job.mapping).map(([k, v]) => [k, String(v)])),
  );
  const [simulated, setSimulated] = useState<string | null>(null);
  const [state, action, pending] = useActionState<RunState, FormData>(async (prev, form) => {
    const next = await runImport(prev, form);
    if (next.result?.dry_run) setSimulated(JSON.stringify(mapping));
    return next;
  }, {});
  const result = state.result;
  const upToDate = simulated === JSON.stringify(mapping);
  const done = job.status === "done" || (result && !result.dry_run);

  if (job.status === "done" && !result) {
    return (
      <div className="card p-4">
        <p>{t("imports.alreadyDone", { created: job.created, failed: job.failed })}</p>
        <Link href="/imports" className="text-brand hover:underline">
          {t("imports.back")}
        </Link>
      </div>
    );
  }

  return (
    <form action={action} className="grid gap-4">
      <input type="hidden" name="job_id" value={job.id} />
      <FormAlert state={state} />
      <section className="card p-4" aria-labelledby="map-title">
        <h2 id="map-title" className="mb-1 text-lg font-semibold">
          {t("imports.step2")}
        </h2>
        <p className="mb-3 text-sm text-muted">{t("imports.step2Help", { total: job.total })}</p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {(job.fields ?? []).map((f) => (
            <label key={f.name} className="flex flex-col gap-1 text-sm">
              <span className="font-medium">
                {f.label}
                {f.required && <span className="text-danger-text"> *</span>}
              </span>
              <select
                name={`map:${f.name}`}
                value={mapping[f.name] ?? ""}
                onChange={(e) => setMapping({ ...mapping, [f.name]: e.target.value })}
                className="input"
                disabled={!!done}
              >
                <option value="">{t("imports.ignore")}</option>
                {job.headers.map((h, i) => (
                  <option key={i} value={i}>
                    {h}
                  </option>
                ))}
              </select>
              {f.help && <span className="text-muted">{f.help}</span>}
            </label>
          ))}
        </div>
      </section>

      <section className="card overflow-x-auto p-4" aria-labelledby="prev-title">
        <h2 id="prev-title" className="mb-2 font-semibold">
          {t("imports.preview", { count: job.preview.length })}
        </h2>
        <table className="w-full text-sm">
          <thead>
            <tr>
              <th className="px-2 py-1 text-start text-muted">#</th>
              {job.headers.map((h, i) => (
                <th key={i} className="px-2 py-1 text-start font-medium">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {job.preview.map((row, r) => (
              <tr key={r}>
                <td className="px-2 py-1 text-muted">{r + 2}</td>
                {row.map((cell, c) => (
                  <td key={c} className="px-2 py-1">
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {result && (
        <section className="card p-4" aria-live="polite" aria-labelledby="res-title">
          <h2 id="res-title" className="mb-2 text-lg font-semibold">
            {result.dry_run ? t("imports.simulated") : t("imports.imported")}
          </h2>
          <p>
            {t(result.dry_run ? "imports.wouldCreate" : "imports.created", { count: result.created })}
            {result.failed > 0 && <> · {t("imports.refused", { count: result.failed })}</>}
          </p>
          {result.errors.length > 0 && (
            <ul className="mt-2 max-h-72 space-y-1 overflow-y-auto text-sm">
              {result.errors.map((e) => (
                <li key={e.row}>
                  <span className="font-medium">{t("imports.line", { n: e.row })}</span> : {e.messages.join(" ; ")}
                </li>
              ))}
            </ul>
          )}
          {!result.dry_run && (
            <Link href="/imports" className="mt-3 inline-block text-brand hover:underline">
              {t("imports.back")}
            </Link>
          )}
        </section>
      )}

      {!done && (
        <div className="flex flex-wrap gap-2">
          <button type="submit" name="mode" value="simulate" className="btn-secondary" disabled={pending}>
            <FlaskConical className="size-4" aria-hidden /> {t("imports.simulate")}
          </button>
          <button type="submit" name="mode" value="import" className="btn-primary" disabled={pending || !upToDate}>
            <Import className="size-4" aria-hidden /> {t("imports.run")}
          </button>
          {!upToDate && <span className="self-center text-sm text-muted">{t("imports.simulateFirst")}</span>}
        </div>
      )}
    </form>
  );
}
