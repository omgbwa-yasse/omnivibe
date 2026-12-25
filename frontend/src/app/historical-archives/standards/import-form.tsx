"use client";

import { useActionState } from "react";

import { type ImportState, type Report, importFile } from "./actions";

function Summary({ kind, r }: { kind: "ead" | "eac"; r: Report }) {
  const head = r.dry_run ? "Simulation" : "Import";
  let line = "";
  if (kind === "ead") {
    line = r.ok
      ? `${r.created ?? r.units} unité(s)${r.dry_run ? " seraient créées" : " créées"}, ${r.creators_new?.length ?? 0} producteur(s) nouveau(x), ${r.terms_new ?? 0} terme(s) d'index nouveau(x), ${r.links ?? 0} rattachement(s).`
      : `${r.units ?? 0} unité(s) lues : rien n'a été écrit.`;
  } else {
    const created = Array.isArray(r.created) ? r.created.length : 0;
    line = r.ok
      ? `${r.records} notice(s) : ${created} créée(s), ${r.updated?.length ?? 0} mise(s) à jour, ${r.relations ?? 0} relation(s).`
      : `${r.records ?? 0} notice(s) lues : rien n'a été écrit.`;
  }
  return (
    <div role="status" className={`card flex flex-col gap-1 px-3 py-2 text-sm ${r.ok ? "" : "border-danger"}`}>
      <p>
        <strong>
          {head} {r.ok ? (r.dry_run ? "réussie" : "réussi") : r.dry_run ? "refusée" : "refusé"}.
        </strong>{" "}
        {line}
      </p>
      {r.dry_run && r.ok && <p className="text-muted">Relancez sans cocher « Simuler » pour importer.</p>}
      {r.errors.map((m) => (
        <p key={m} className="text-danger">
          {m}
        </p>
      ))}
      {r.warnings.map((m) => (
        <p key={m} className="text-muted">
          {m}
        </p>
      ))}
    </div>
  );
}

/** Upload an EAD or EAC-CPF file, simulated by default. */
export function ImportForm({
  kind,
  entity,
  fonds,
}: {
  kind: "ead" | "eac";
  entity: number;
  fonds?: { id: number; reference_code: string; title: string }[];
}) {
  const [state, action, pending] = useActionState<ImportState, FormData>(importFile, {});
  return (
    <div className="flex flex-col gap-2">
      <form action={action} className="flex flex-wrap items-center gap-3">
        <input type="hidden" name="kind" value={kind} />
        <input type="hidden" name="entity" value={entity} />
        <label className="text-sm">
          <span className="sr-only">Fichier {kind === "ead" ? "EAD" : "EAC-CPF"}</span>
          <input type="file" name="file" accept=".xml,application/xml,text/xml" required className="text-sm" />
        </label>
        {kind === "ead" && fonds && (
          <label className="flex items-center gap-1 text-sm">
            Sous
            <select name="parent" className="input" defaultValue="">
              <option value="">— nouveau fonds —</option>
              {fonds.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.reference_code} · {f.title}
                </option>
              ))}
            </select>
          </label>
        )}
        <label className="flex items-center gap-1 text-sm">
          <input type="checkbox" name="dry_run" defaultChecked /> Simuler d&apos;abord
        </label>
        <button type="submit" className="btn-secondary" disabled={pending}>
          {pending ? "…" : kind === "ead" ? "Importer l'instrument de recherche" : "Importer les notices"}
        </button>
      </form>
      {state.error && (
        <p role="alert" className="text-sm text-danger">
          {state.error}
        </p>
      )}
      {state.report && <Summary kind={kind} r={state.report} />}
    </div>
  );
}
