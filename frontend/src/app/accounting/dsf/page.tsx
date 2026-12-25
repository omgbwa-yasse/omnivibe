import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "États financiers et DSF" };

type Year = { id: string; name: string; year_state: string; state: string };
type Line = { code: string; label: string; side: string; amount: string; previous: string };
type Pack = {
  id: string;
  year: string;
  currency: string;
  previous: string | null;
  state: string;
  state_label: string;
  year_state: string;
  identity: Record<string, string>;
  balance_sheet: Line[];
  income_statement: Line[];
  totals: { result: string };
  checks: { code: string; label: string; ok: boolean; detail?: string }[];
  ok: boolean;
  reference: string;
  filed_on: string | null;
  can_act: boolean;
};

const IDENTITY: [string, string][] = [
  ["niu", "NIU"],
  ["rccm", "RCCM"],
  ["activity", "Activité principale"],
  ["tax_centre", "Centre des impôts"],
  ["regime", "Régime fiscal"],
];

function Statement({ title, lines, cur }: { title: string; lines: Line[]; cur: string }) {
  const n = (v: string) => Number(v).toLocaleString("fr-FR");
  return (
    <section className="card overflow-x-auto p-4">
      <h2 className="mb-2 font-semibold">{title}</h2>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-muted">
            <th className="py-1 pr-2">Réf.</th>
            <th className="pr-2">Rubrique</th>
            <th className="pr-2 text-right">N ({cur})</th>
            <th className="text-right">N-1</th>
          </tr>
        </thead>
        <tbody>
          {lines.map((l) => (
            <tr key={l.code} className="border-t border-line">
              <td className="py-1 pr-2 font-mono">{l.code}</td>
              <td className="pr-2">{l.label}</td>
              <td className="pr-2 text-right tabular-nums">{n(l.amount)}</td>
              <td className="text-right tabular-nums text-muted">{n(l.previous)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

/** Add-on accounting_dsf_cm: SYSCOHADA statements N / N-1, checks, freeze and filing of the DSF. */
export default async function DsfPage({ searchParams }: { searchParams: Promise<{ year?: string }> }) {
  const { year } = await searchParams;
  let years: Year[];
  let p: Pack | null = null;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    years = (await request<{ items: Year[] }>("GET", `/accounting_dsf_cm/years?entity=${entity.id}`)).items;
    const id = year ?? years[0]?.id;
    if (id) p = await request<Pack>("GET", `/accounting_dsf_cm/years/${id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = p ? `/accounting/dsf?year=${p.id}` : "/accounting/dsf";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Comptabilité", href: "/accounting" }, { label: "États financiers et DSF" }]} />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">États financiers et DSF</h1>
          <nav aria-label="Exercices" className="flex flex-wrap gap-1">
            {years.map((y) => (
              <Link
                key={y.id}
                href={`/accounting/dsf?year=${y.id}`}
                aria-current={p?.id === y.id ? "page" : undefined}
                className={`rounded-md px-3 py-1 text-sm ${p?.id === y.id ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
              >
                {y.name}
              </Link>
            ))}
          </nav>
          {p && (
            <a href={`/accounting/dsf/export?year=${p.id}`} className="btn-secondary ml-auto">
              Exporter la liasse (CSV)
            </a>
          )}
        </div>
        {!p ? (
          <p className="text-muted">Aucun exercice comptable.</p>
        ) : (
          <>
            <p className="text-sm">
              Exercice {p.year} ({p.year_state === "closed" ? "clôturé" : "ouvert"}) · liasse{" "}
              <strong>{p.state_label}</strong>
              {p.reference && ` · dépôt ${p.reference} du ${formatDate(p.filed_on, "fr")}`} · résultat{" "}
              <strong>
                {Number(p.totals.result).toLocaleString("fr-FR")} {p.currency}
              </strong>
              {!p.previous && " · pas d'exercice N-1"}
            </p>
            <section className="card flex flex-col gap-2 p-4">
              <h2 className="font-semibold">Contrôles de cohérence</h2>
              {p.checks.map((c) => (
                <p key={c.code} className="text-sm">
                  <span className={c.ok ? "text-success" : "font-medium text-danger"}>{c.ok ? "✓" : "✗"}</span>{" "}
                  {c.label}
                  {!c.ok && c.detail && <span className="text-muted"> ({c.detail})</span>}
                </p>
              ))}
            </section>
            <section className="card flex flex-col gap-2 p-4">
              <h2 className="font-semibold">Fiche d&apos;identification</h2>
              {p.state === "draft" && p.can_act ? (
                <AddonButton
                  path={`/accounting_dsf_cm/years/${p.id}/identity`}
                  page={page}
                  label="Enregistrer"
                  ok="Identification enregistrée."
                >
                  {IDENTITY.map(([k, label]) => (
                    <input
                      key={k}
                      name={k}
                      defaultValue={p.identity[k]}
                      placeholder={label}
                      aria-label={label}
                      className="input w-44"
                    />
                  ))}
                </AddonButton>
              ) : (
                <p className="text-sm">
                  {IDENTITY.map(([k, label]) => `${label} : ${p.identity[k] || "—"}`).join(" · ")}
                </p>
              )}
            </section>
            <Statement title="Bilan" lines={p.balance_sheet} cur={p.currency} />
            <Statement title="Compte de résultat" lines={p.income_statement} cur={p.currency} />
            {p.can_act && p.state === "draft" && (
              <AddonButton
                path={`/accounting_dsf_cm/years/${p.id}/freeze`}
                page={page}
                label="Figer la liasse"
                ok="Liasse figée."
                primary
              />
            )}
            {p.can_act && p.state === "frozen" && (
              <AddonButton
                path={`/accounting_dsf_cm/years/${p.id}/file`}
                page={page}
                label="Déclarer déposée"
                ok="Dépôt enregistré."
              >
                <input
                  name="reference"
                  placeholder="N° de dépôt DGI"
                  aria-label="Numéro de dépôt"
                  className="input w-44"
                  required
                />
                <input name="filed_on" type="date" aria-label="Date du dépôt" className="input w-auto" />
              </AddonButton>
            )}
          </>
        )}
      </div>
    </>
  );
}
