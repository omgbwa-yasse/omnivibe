import type { Metadata } from "next";
import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { budgetsOf } from "@/lib/budgets";
import { currentEntity } from "@/lib/entity";

import { createBudget } from "./actions";
import { STATUS_TONE } from "./status";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("budgets.title") };
}

/** Module 29 — list of budgets with their execution rate (R01). */
export default async function BudgetsPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let list;
  try {
    list = await budgetsOf(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency, maximumFractionDigits: 0 }).format(
      Number(v),
    );
  const pct = (used: number, credit: number) => (credit ? Math.round((used / credit) * 100) : 0);
  const create = list.can.includes("budgets.prepare") && (
    <SubmitForm action={createBudget} label={t("budgets.new")}>
      <input type="hidden" name="entity_id" value={entity.id} />
      <Field name="name" label={t("budgets.name")} required defaultValue={t("budgets.defaultName")} />
      <Field name="year" type="number" label={t("budgets.year")} required defaultValue={new Date().getFullYear() + 1} />
      <Field name="start" type="date" label={t("budgets.start")} hint={t("budgets.periodHint")} />
      <Field name="end" type="date" label={t("budgets.end")} />
    </SubmitForm>
  );

  return (
    <>
      <ControlPanel crumbs={[{ label: t("budgets.title") }]}>{create}</ControlPanel>
      <div className="flex flex-col gap-4 p-4">
        <nav className="flex flex-wrap gap-1" aria-label="Add-ons">
          <AddonLink addon="budgets_public_sector" href="/apps/budgets_public_sector" label="Chaîne de la dépense" />
          <AddonLink addon="budgets_projects" href="/apps/budgets_projects" label="Budgets de projet" />
        </nav>
        {list.data.length === 0 ? (
          <EmptyState title={t("budgets.empty")} action={create || undefined} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("budgets.title")}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("budgets.name")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("budgets.year")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("budgets.statusLabel")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("budgets.expenseCredit")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("budgets.expenseUsed")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("budgets.incomeCredit")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("budgets.incomeActual")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {list.data.map((b) => {
                  const used = Number(b.expense.committed) + Number(b.expense.actual);
                  return (
                    <tr key={b.id} className="border-b border-line">
                      <th scope="row" className="p-2 text-left font-normal">
                        <Link href={`/budgets/${b.id}`} className="text-brand hover:underline">
                          {b.name}
                        </Link>
                        {b.kind === "amending" && (
                          <span className="ml-2 text-xs text-muted">{t("budgets.amending")}</span>
                        )}
                      </th>
                      <td className="p-2">{b.year}</td>
                      <td className="p-2">
                        <Badge tone={STATUS_TONE[b.status]}>{t(`budgets.status.${b.status}`)}</Badge>
                      </td>
                      <td className="p-2 text-right tabular-nums">{money(b.expense.credit)}</td>
                      <td className="p-2 text-right tabular-nums">
                        {money(String(used))}{" "}
                        <span className="text-muted">({pct(used, Number(b.expense.credit))} %)</span>
                      </td>
                      <td className="p-2 text-right tabular-nums">{money(b.income.credit)}</td>
                      <td className="p-2 text-right tabular-nums">{money(b.income.actual)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
