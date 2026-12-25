import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

import { PayrollTabs } from "../tabs";

export const metadata: Metadata = { title: "Déclarations sociales et fiscales" };

type Row = {
  id: string;
  type: string;
  period: string;
  due_on: string;
  state: string;
  state_label: string;
  amount_due: string;
  reference: string;
  filed_on: string | null;
  paid_amount: string | null;
  receipt: string;
  late: boolean;
  soon: boolean;
  employees: number;
};
type Board = { year: number; items: Row[]; late: number; due: string; paid: string; can_act: boolean };

const money = (v: string | null) => (v == null ? "—" : `${Number(v).toLocaleString("fr-FR")} XAF`);
const day = (d: string | null) => formatDate(d, "fr");

/** Add-on payroll_cm_declarations: filing and payment of the DIPE, late items, annual summary. */
export default async function DeclarationsPage({ searchParams }: { searchParams: Promise<{ year?: string }> }) {
  const { year: y } = await searchParams;
  const year = Number(y) || new Date().getFullYear();
  let data: Board;
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    data = await request<Board>("GET", `/payroll_cm_declarations/board?entity=${eid}&year=${year}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/payroll/declarations";
  const csv = `/payroll/file?path=${encodeURIComponent(`payroll_cm_declarations/annual`)}&as=${encodeURIComponent(`entity=${eid}&year=${year}&format=csv`)}`;
  return (
    <>
      <ControlPanel crumbs={[{ label: "Paie", href: "/payroll" }, { label: "Déclarations" }]} />
      <PayrollTabs current={page} />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-xl font-semibold">Déclarations {year}</h1>
          <form className="flex gap-1">
            <label htmlFor="year" className="sr-only">
              Année
            </label>
            <input id="year" name="year" type="number" defaultValue={year} className="input w-24" />
            <button className="btn-secondary">Voir</button>
          </form>
          <a href={csv} className="btn-secondary ml-auto">
            Récapitulatif annuel (CSV)
          </a>
        </div>
        <div className="flex flex-wrap gap-2 text-sm">
          <span className="card px-3 py-2">
            En retard : <strong className={data.late ? "text-danger" : ""}>{data.late}</strong>
          </span>
          <span className="card px-3 py-2">
            Reste à payer : <strong>{money(data.due)}</strong>
          </span>
          <span className="card px-3 py-2">
            Payé : <strong>{money(data.paid)}</strong>
          </span>
        </div>
        {data.items.length === 0 && (
          <p className="text-muted">
            Aucune déclaration cette année : elles sont produites à la clôture de chaque mois de paie.
          </p>
        )}
        {data.items.map((r) => (
          <section key={r.id} className="card flex flex-col gap-2 p-4">
            <div className="flex flex-wrap items-baseline gap-2">
              <span className="font-medium">
                {r.type} {r.period}
              </span>
              <span className="text-sm text-muted">{r.employees} salariés</span>
              <span
                className={`ml-auto text-sm ${r.late ? "font-medium text-danger" : r.soon ? "text-warning" : "text-muted"}`}
              >
                {r.state_label} · échéance {day(r.due_on)}
                {r.late && " · en retard"}
              </span>
            </div>
            <p className="text-sm">
              À payer : <strong>{money(r.amount_due)}</strong>
              {r.reference && ` · dépôt ${r.reference} du ${day(r.filed_on)}`}
              {r.receipt && ` · payé ${money(r.paid_amount)}, quittance ${r.receipt}`}
            </p>
            {data.can_act && r.state === "to_file" && (
              <AddonButton
                path={`/payroll_cm_declarations/declarations/${r.id}/file`}
                page={page}
                label="Déposée"
                ok="Dépôt enregistré."
              >
                <label className="sr-only" htmlFor={`ref-${r.id}`}>
                  Numéro de dépôt
                </label>
                <input id={`ref-${r.id}`} name="reference" placeholder="N° de dépôt" className="input w-40" required />
                <input name="filed_on" type="date" aria-label="Date du dépôt" className="input w-auto" />
              </AddonButton>
            )}
            {data.can_act && r.state === "filed" && (
              <AddonButton
                path={`/payroll_cm_declarations/declarations/${r.id}/pay`}
                page={page}
                label="Payée"
                ok="Paiement enregistré."
              >
                <input
                  name="amount"
                  inputMode="decimal"
                  defaultValue={r.amount_due}
                  aria-label="Montant payé"
                  className="input w-32"
                />
                <input
                  name="receipt"
                  placeholder="N° de quittance"
                  aria-label="Numéro de quittance"
                  className="input w-40"
                  required
                />
                <input name="paid_on" type="date" aria-label="Date du paiement" className="input w-auto" />
              </AddonButton>
            )}
          </section>
        ))}
      </div>
    </>
  );
}
