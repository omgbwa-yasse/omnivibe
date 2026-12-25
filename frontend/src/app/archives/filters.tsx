"use client";

import Link from "next/link";
import { Filter, X } from "lucide-react";

import { FILTER_KEYS, type FilterValues } from "./filter-keys";

type Option = { value: string; label: string };

/** Filter bar of the archives home: each change applies at once (GET form, the URL keeps the filters). */
export function ArchiveFilters({
  values,
  keep,
  plan,
  producers,
  types,
  clearHref,
}: {
  values: FilterValues;
  /** Other parameters to keep (search, display, tab). */
  keep: Record<string, string | undefined>;
  plan: Option[];
  producers: Option[];
  types: Option[];
  clearHref: string;
}) {
  const active = FILTER_KEYS.filter((k) => values[k]).length;
  const select = (name: keyof FilterValues, label: string, options: Option[], all = "Tous") => (
    <label className="flex min-w-0 flex-col gap-0.5 text-xs text-muted">
      {label}
      <select
        name={name}
        defaultValue={values[name] ?? ""}
        className={`input h-8 max-w-56 py-0 text-sm ${values[name] ? "border-brand text-brand" : ""}`}
      >
        <option value="">{all}</option>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
  return (
    <form
      action="/archives"
      className="card flex flex-wrap items-end gap-3 p-3"
      aria-label="Filtres"
      onChange={(e) => e.currentTarget.requestSubmit()}
    >
      <Filter className="mb-2 size-4 text-muted" aria-hidden />
      {Object.entries(keep).map(([k, v]) => v && <input key={k} type="hidden" name={k} value={v} />)}
      {select("plan", "Plan de classement", plan)}
      {select("producer", "Producteur", producers)}
      {select(
        "recent",
        "Récents",
        [
          { value: "1", label: "Aujourd'hui" },
          { value: "7", label: "7 derniers jours" },
          { value: "30", label: "30 derniers jours" },
          { value: "365", label: "12 derniers mois" },
        ],
        "Toutes dates",
      )}
      {select("type", "Type de document", types)}
      {select("status", "Statut", [
        { value: "active", label: "Actifs" },
        { value: "closed", label: "Clos" },
        { value: "kept", label: "Conservés" },
        { value: "destroyed", label: "Éliminés" },
      ])}
      {select("confidential", "Confidentialité", [
        { value: "true", label: "Confidentiels" },
        { value: "false", label: "Non confidentiels" },
      ])}
      <noscript>
        <button className="btn-secondary">Filtrer</button>
      </noscript>
      {active > 0 && (
        <Link href={clearHref} className="btn-secondary mb-0.5 h-8 text-sm">
          <X className="size-4" aria-hidden /> Effacer les filtres ({active})
        </Link>
      )}
    </form>
  );
}
