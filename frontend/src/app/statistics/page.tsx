import type { Metadata } from "next";
import Link from "next/link";
import { createElement } from "react";
import { BarChart3, Download, FileSpreadsheet } from "lucide-react";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { listModules, request } from "@/lib/api";
import type { FieldMeta, ModuleSchema, ResourceMeta } from "@/lib/apps";
import { APPS, APP_GROUPS } from "@/lib/apps-catalog";
import { NoEntity, currentEntity } from "@/lib/entity";
import { MODULE_HREF } from "@/lib/module-routes";
import { AddonLink } from "@/components/addon-link";
import { recordIcon } from "@/lib/record-icons";

import { AutoForm } from "./auto-form";

export const metadata: Metadata = { title: "Statistiques" };

type Search = Promise<Record<string, string | string[] | undefined>>;
type Group = { key: unknown; label: string; value: number | string; count: number };
type Summary = {
  total: number;
  measure: string;
  measure_field: string;
  value: number | string;
  group: string;
  groups: Group[];
};
type Option = { value: string; label: string };
type Rows = { total: number; columns: string[]; rows: unknown[][]; truncated: boolean };

// Base modules with their own screens that have nothing to count here (or are counted elsewhere).
const NOT_BASE = new Set(["ai_shell", "ai_gateway", "ai_assistant", "studio", "dashboards", "chat", "tax_engine"]);

const RESERVED = new Set(["module", "res", "group", "measure", "q"]);
const SHOWN_ROWS = 200;

/** Fields offered as filters: lists of choices, yes/no, dates and amounts (the most useful first). */
function filterFields(r: ResourceMeta): FieldMeta[] {
  const rank: Partial<Record<FieldMeta["type"], number>> = {
    choice: 0,
    relation: 1,
    boolean: 2,
    date: 3,
    datetime: 4,
    decimal: 5,
  };
  const skip = new Set(["updated_at", "updated_by_id", "created_by_id"]);
  // At most 4 link lists (each one is read from the server).
  const links = r.fields.filter((f) => f.type === "relation" && !skip.has(f.name)).slice(0, 4);
  return r.fields
    .filter((f) => rank[f.type] !== undefined && f.type !== "relation" && !RESERVED.has(f.name) && !skip.has(f.name))
    .concat(links)
    .sort((a, b) => rank[a.type]! - rank[b.type]!)
    .slice(0, 12);
}

const groupable = (r: ResourceMeta) =>
  r.fields.filter(
    (f) => ["choice", "boolean", "relation", "date", "datetime"].includes(f.type) && f.name !== "updated_at",
  );

const cap = (t = "") => t.charAt(0).toUpperCase() + t.slice(1);

const fmt = (v: number | string, intl: string) => {
  const n = Number(v);
  return Number.isFinite(n) ? n.toLocaleString(intl, { maximumFractionDigits: 2 }) : String(v);
};

/** Statistics app: pick a module, a kind of record and filters; read the groups, open the list, export. */
export default async function StatisticsPage({ searchParams }: { searchParams: Search }) {
  const sp = Object.fromEntries(
    Object.entries(await searchParams).map(([k, v]) => [k, Array.isArray(v) ? (v[0] ?? "") : (v ?? "")]),
  ) as Record<string, string>;
  const { locale } = await getT();
  const en = locale.startsWith("en");
  const intl = en ? "en-GB" : "fr-FR";
  const T = (fr: string, enText: string) => (en ? enText : fr);
  let base: { module: string; label: string }[] = [];
  try {
    const installed = await listModules();
    base = installed
      .filter((m) => MODULE_HREF[m.name] && !NOT_BASE.has(m.name) && m.enabled !== false)
      .map((m) => ({ module: m.name, label: m.label }))
      .sort((a, b) => a.label.localeCompare(b.label, intl));
  } catch {
    base = [];
  }
  const mod = APPS.some((a) => a.module === sp.module) || base.some((b) => b.module === sp.module) ? sp.module : "";

  let s: ModuleSchema | null = null;
  let res: ResourceMeta | undefined;
  let summary: Summary | null = null;
  let rows: Rows | null = null;
  let linkOptions: Record<string, Option[]> = {};
  const query = new URLSearchParams();
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    if (mod) {
      s = await request<ModuleSchema>("GET", `/statistics/${mod}/_schema`);
      res = s.resources.find((r) => r.slug === sp.res) ?? s.resources[0];
    }
    if (res) {
      query.set("entity", String(entity.id));
      const allowed = new Set(filterFields(res).flatMap((f) => [f.name, `${f.name}__gte`, `${f.name}__lte`]));
      for (const [k, v] of Object.entries(sp)) if (v && (allowed.has(k) || k === "q")) query.set(k, v);
      if (sp.group) query.set("group", sp.group);
      if (sp.measure) query.set("measure", sp.measure);
      const base = `/statistics/${mod}/${res.slug}`;
      const links = filterFields(res).filter((f) => f.type === "relation");
      const [sum, list, ...opts] = await Promise.all([
        request<Summary>("GET", `${base}?${query}`),
        request<Rows>("GET", `${base}?${query}&rows=1&limit=${SHOWN_ROWS}`),
        // Lists of the link filters: the linked records used by this kind of record (not narrowed by the filters).
        ...links.map((f) =>
          request<{ options: Option[] }>("GET", `${base}?entity=${entity.id}&options=${f.name}`)
            .then((o) => o.options)
            .catch(() => [] as Option[]),
        ),
      ]);
      summary = sum;
      rows = list;
      linkOptions = Object.fromEntries(links.map((f, i) => [f.name, opts[i] as Option[]]));
    }
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? T("Aucune entité accessible.", "No entity.") : error} />;
  }

  const exportHref = (format: "csv" | "xlsx", detail = false) => {
    const q = new URLSearchParams(query);
    q.set("module", mod);
    q.set("res", res!.slug);
    q.set("format", format);
    if (detail) q.set("rows", "1");
    return `/statistics/export?${q}`;
  };
  const numbers =
    res?.fields.filter((f) => f.type === "decimal" || f.type === "integer").filter((f) => f.name !== "id") ?? [];
  const max = Math.max(1, ...(summary?.groups ?? []).map((g) => Number(g.value) || 0));
  const label = (a: (typeof APPS)[number]) => (en ? a.en : a.fr);

  return (
    <>
      <ControlPanel crumbs={[{ label: T("Statistiques", "Statistics") }]} />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex items-center gap-3">
          <span className="rounded-md bg-brand-subtle p-2 text-brand">
            <BarChart3 className="size-6" aria-hidden />
          </span>
          <div>
            <h1 className="text-xl font-semibold">{T("Statistiques", "Statistics")}</h1>
            <p className="text-sm text-muted">
              {T(
                "Choisissez une application et un type de fiche, filtrez, puis consultez ou exportez le résultat.",
                "Choose an app and a kind of record, filter, then read or export the result.",
              )}
            </p>
          </div>
        </div>

        <AutoFormBlock>
          <fieldset className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <legend className="sr-only">{T("Source", "Source")}</legend>
            <label className="flex flex-col gap-1 text-sm">
              <span className="font-medium">{T("Application", "App")}</span>
              <select name="module" defaultValue={mod} className="input">
                <option value="">{T("— Choisir —", "— Choose —")}</option>
                {base.length > 0 && (
                  <optgroup label={T("Modules de base", "Base modules")}>
                    {base.map((b) => (
                      <option key={b.module} value={b.module}>
                        {b.label}
                      </option>
                    ))}
                  </optgroup>
                )}
                {APP_GROUPS.map((g) => {
                  const apps = APPS.filter((a) => a.group === g.id);
                  return apps.length ? (
                    <optgroup key={g.id} label={en ? g.en : g.fr}>
                      {apps.map((a) => (
                        <option key={a.module} value={a.module}>
                          {label(a)}
                        </option>
                      ))}
                    </optgroup>
                  ) : null;
                })}
              </select>
            </label>
            {s && res && (
              <label className="flex flex-col gap-1 text-sm">
                <span className="font-medium">{T("Type de fiche", "Kind of record")}</span>
                <select name="res" defaultValue={res.slug} className="input">
                  {s.resources.map((r) => (
                    <option key={r.slug} value={r.slug}>
                      {r.label_plural}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {res && (
              <>
                <label className="flex flex-col gap-1 text-sm">
                  <span className="font-medium">{T("Regrouper par", "Group by")}</span>
                  <select name="group" defaultValue={sp.group ?? ""} className="input" data-filter>
                    <option value="">{T("Aucun regroupement", "No grouping")}</option>
                    {groupable(res).map((f) => (
                      <option key={f.name} value={f.name}>
                        {cap(f.label)}
                        {f.type === "date" || f.type === "datetime" ? T(" (par mois)", " (by month)") : ""}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="flex flex-col gap-1 text-sm">
                  <span className="font-medium">{T("Mesure", "Measure")}</span>
                  <select name="measure" defaultValue={sp.measure ?? "count"} className="input" data-filter>
                    <option value="count">{T("Nombre de fiches", "Number of records")}</option>
                    {numbers.map((f) => (
                      <option key={`sum:${f.field}`} value={`sum:${f.field}`}>
                        {T("Somme", "Sum")} — {cap(f.label)}
                      </option>
                    ))}
                    {numbers.map((f) => (
                      <option key={`avg:${f.field}`} value={`avg:${f.field}`}>
                        {T("Moyenne", "Average")} — {cap(f.label)}
                      </option>
                    ))}
                  </select>
                </label>
              </>
            )}
          </fieldset>

          {res && (
            <details
              className="card p-3"
              open={filterFields(res).some((f) => sp[f.name] || sp[`${f.name}__gte`] || sp[`${f.name}__lte`]) || !!sp.q}
            >
              <summary className="cursor-pointer text-sm font-medium">{T("Filtres", "Filters")}</summary>
              <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <label className="flex flex-col gap-1 text-sm">
                  <span>{T("Recherche", "Search")}</span>
                  <input name="q" defaultValue={sp.q ?? ""} className="input" data-filter />
                </label>
                {filterFields(res)
                  .filter((f) => f.type !== "relation" || linkOptions[f.name]?.length)
                  .map((f) => (
                    <FilterControl key={f.name} f={f} sp={sp} T={T} options={linkOptions[f.name]} />
                  ))}
              </div>
              <div className="mt-3 flex gap-2">
                <button type="submit" className="btn-primary">
                  {T("Appliquer", "Apply")}
                </button>
                <Link href={`/statistics?module=${mod}&res=${res.slug}`} className="btn-secondary">
                  {T("Effacer les filtres", "Clear filters")}
                </Link>
              </div>
            </details>
          )}
        </AutoFormBlock>

        {s && !res && (
          <p className="card p-6 text-center text-muted">
            {T("Vous n'avez accès à aucune fiche de cette application.", "You cannot read any record of this app.")}
          </p>
        )}

        {!mod && (
          <p className="card p-6 text-center text-muted">
            {T("Choisissez une application pour afficher ses statistiques.", "Choose an app to see its statistics.")}
          </p>
        )}

        {res && summary && rows && (
          <>
            <section aria-label={T("Résultat", "Result")} className="flex flex-wrap items-center gap-2">
              <div className="flex min-w-36 flex-col rounded-lg border border-line bg-surface px-3 py-1.5">
                <span className="text-lg font-semibold tabular-nums">{fmt(summary.total, intl)}</span>
                <span className="text-xs text-muted">{T("Fiches retenues", "Matching records")}</span>
              </div>
              {summary.measure !== "count" && (
                <div className="flex min-w-36 flex-col rounded-lg border border-line bg-surface px-3 py-1.5">
                  <span className="text-lg font-semibold tabular-nums">{fmt(summary.value, intl)}</span>
                  <span className="text-xs text-muted">
                    {summary.measure === "sum" ? T("Somme", "Sum") : T("Moyenne", "Average")} —{" "}
                    {res.fields.find((f) => f.field === summary.measure_field)?.label}
                  </span>
                </div>
              )}
              <div className="ms-auto flex flex-wrap gap-2">
                <AddonLink
                  addon="statistics_schedule"
                  href={`/statistics/schedules?${new URLSearchParams({ module: mod, res: res!.slug, query: query.toString() })}`}
                  label={T("Programmer l'envoi", "Schedule by email")}
                />
                <a href={exportHref("xlsx")} className="btn-secondary" download>
                  <FileSpreadsheet className="size-4" aria-hidden /> Excel
                </a>
                <a href={exportHref("csv")} className="btn-secondary" download>
                  <Download className="size-4" aria-hidden /> CSV
                </a>
                <a href={exportHref("xlsx", true)} className="btn-secondary" download>
                  <FileSpreadsheet className="size-4" aria-hidden /> {T("Détail Excel", "Detail Excel")}
                </a>
                <a href={exportHref("csv", true)} className="btn-secondary" download>
                  <Download className="size-4" aria-hidden /> {T("Détail CSV", "Detail CSV")}
                </a>
              </div>
            </section>

            {summary.group && (
              <section className="card overflow-x-auto p-0">
                <table className="w-full text-sm">
                  <thead className="bg-canvas text-start text-muted">
                    <tr>
                      <th className="px-3 py-2 text-start">
                        {cap(res.fields.find((f) => f.name === summary.group)?.label)}
                      </th>
                      <th className="px-3 py-2 text-end">{T("Fiches", "Records")}</th>
                      {summary.measure !== "count" && <th className="px-3 py-2 text-end">{T("Valeur", "Value")}</th>}
                      <th className="w-1/3 px-3 py-2" aria-hidden />
                    </tr>
                  </thead>
                  <tbody>
                    {summary.groups.map((g) => (
                      <tr key={String(g.key)} className="border-t border-line">
                        <td className="px-3 py-1.5">{g.label}</td>
                        <td className="px-3 py-1.5 text-end tabular-nums">{fmt(g.count, intl)}</td>
                        {summary.measure !== "count" && (
                          <td className="px-3 py-1.5 text-end tabular-nums">{fmt(g.value, intl)}</td>
                        )}
                        <td className="px-3 py-1.5">
                          <span
                            className="block h-2 rounded bg-brand"
                            style={{ width: `${Math.max(2, ((Number(g.value) || 0) / max) * 100)}%` }}
                          />
                        </td>
                      </tr>
                    ))}
                    {!summary.groups.length && (
                      <tr>
                        <td colSpan={4} className="px-3 py-4 text-center text-muted">
                          {T("Aucune fiche.", "No record.")}
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </section>
            )}

            <details className="card p-0">
              <summary className="flex cursor-pointer items-center gap-2 px-3 py-2 text-sm font-medium">
                {createElement(recordIcon(res), { className: "size-4 text-brand", "aria-hidden": true })}
                {T("Liste des fiches", "List of records")} ({fmt(rows.total, intl)})
                {rows.truncated && (
                  <span className="text-xs font-normal text-muted">
                    — {T(`${SHOWN_ROWS} premières ; l'export contient tout`, `first ${SHOWN_ROWS}; the export has all`)}
                  </span>
                )}
              </summary>
              <div className="max-h-[60vh] overflow-auto">
                <table className="w-full text-sm whitespace-nowrap">
                  <thead className="sticky top-0 bg-canvas text-muted">
                    <tr>
                      {rows.columns.map((c) => (
                        <th key={c} className="px-3 py-2 text-start first-letter:uppercase">
                          {c}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.rows.map((r, i) => (
                      <tr key={i} className="border-t border-line">
                        {r.map((c, j) => (
                          <td key={j} className="max-w-64 truncate px-3 py-1">
                            {c === null || c === ""
                              ? "—"
                              : typeof c === "boolean"
                                ? c
                                  ? T("Oui", "Yes")
                                  : T("Non", "No")
                                : String(c)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          </>
        )}
      </div>
    </>
  );
}

function FilterControl({
  f,
  sp,
  T,
  options: links,
}: {
  f: FieldMeta;
  sp: Record<string, string>;
  T: (fr: string, en: string) => string;
  options?: Option[];
}) {
  if (f.type === "choice" || f.type === "boolean" || f.type === "relation") {
    const options =
      f.type === "relation"
        ? (links ?? [])
        : f.type === "choice"
          ? (f.choices ?? [])
          : [
              { value: "1", label: T("Oui", "Yes") },
              { value: "0", label: T("Non", "No") },
            ];
    return (
      <label className="flex flex-col gap-1 text-sm">
        <span className="first-letter:uppercase">{f.label}</span>
        <select name={f.name} defaultValue={sp[f.name] ?? ""} className="input" data-filter>
          <option value="">{T("Tous", "All")}</option>
          {options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
      </label>
    );
  }
  const type = f.type === "decimal" ? "number" : "date";
  return (
    <fieldset className="flex flex-col gap-1 text-sm">
      <legend className="first-letter:uppercase">{f.label}</legend>
      <div className="flex gap-1">
        <input
          type={type}
          name={`${f.name}__gte`}
          defaultValue={sp[`${f.name}__gte`] ?? ""}
          aria-label={`${f.label} — ${T("à partir de", "from")}`}
          placeholder={T("de", "from")}
          className="input min-w-0 flex-1"
          data-filter
        />
        <input
          type={type}
          name={`${f.name}__lte`}
          defaultValue={sp[`${f.name}__lte`] ?? ""}
          aria-label={`${f.label} — ${T("jusqu'à", "to")}`}
          placeholder={T("à", "to")}
          className="input min-w-0 flex-1"
          data-filter
        />
      </div>
    </fieldset>
  );
}

function AutoFormBlock({ children }: { children: React.ReactNode }) {
  return <AutoForm className="flex flex-col gap-3">{children}</AutoForm>;
}
