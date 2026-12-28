import { AddonLink } from "@/components/addon-link";
import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { computeTaxes, taxGroupsOf, taxesOf, taxRegimesOf, type TaxComputation } from "@/lib/finance";

import { addRate, createTax, installTaxes, toggleTax } from "./actions";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("taxes.title") };
}

type SP = {
  amount?: string;
  group?: string;
  regime?: string;
  date?: string;
  direction?: string;
  included?: string;
  all?: string;
};

/** Module 26 — taxes and dated rates (F01), groups and regimes (F02), simulator (F04). */
export default async function TaxesPage({ searchParams }: { searchParams: Promise<SP> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  const load = async () => {
    const [taxes, groups, regimes] = await Promise.all([
      taxesOf(entity.id, sp.all === "1"),
      taxGroupsOf(entity.id),
      taxRegimesOf(entity.id),
    ]);
    const manage = taxes.can.includes("tax_engine.manage_tax");
    let sim: TaxComputation | null = null;
    let simError: unknown = null;
    if (sp.amount && sp.group) {
      try {
        sim = await computeTaxes(entity.id, {
          date: sp.date || undefined,
          direction: sp.direction || "sale",
          regime: sp.regime || "",
          prices_include_tax: sp.included === "on",
          lines: [{ amount: sp.amount, group: sp.group }],
        });
      } catch (error) {
        simError = error;
      }
    }
    const money = (v: string) =>
      new Intl.NumberFormat(intl, { style: "currency", currency: sim?.currency ?? entity.currency }).format(Number(v));
    return { taxes, groups, regimes, manage, sim, simError, money };
  };
  let loaded: Awaited<ReturnType<typeof load>>;
  try {
    loaded = await load();
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const { taxes, groups, regimes, manage, sim, simError, money } = loaded;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("taxes.title") }]} />
      <div className="flex flex-col gap-6 p-4">
        <nav className="flex flex-wrap gap-1" aria-label="Add-ons">
          <AddonLink addon="tax_withholding" href="/apps/tax_withholding" label="Retenues à la source" />
          <AddonLink addon="tax_einvoicing" href="/apps/tax_einvoicing" label="Facturation électronique" />
        </nav>
        {taxes.data.length === 0 && (
          <EmptyState
            title={t("taxes.none")}
            action={
              manage ? (
                <SubmitForm action={installTaxes} label={t("taxes.install")}>
                  <input type="hidden" name="entity_id" value={entity.id} />
                </SubmitForm>
              ) : undefined
            }
          />
        )}
        <section aria-label={t("taxes.simulator")} className="rounded border border-line bg-surface p-3">
          <h2 className="mb-2 text-lg font-semibold">{t("taxes.simulator")}</h2>
          <form className="flex flex-wrap items-end gap-3 text-sm">
            <label className="flex flex-col gap-1">
              {t("accounting.amount")}
              <input name="amount" defaultValue={sp.amount} inputMode="decimal" className="input" required />
            </label>
            <label className="flex flex-col gap-1">
              {t("taxes.group")}
              <select name="group" defaultValue={sp.group} className="input" required>
                {groups.data.map((g) => (
                  <option key={g.id} value={g.code}>
                    {g.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1">
              {t("taxes.regime")}
              <select name="regime" defaultValue={sp.regime ?? ""} className="input">
                <option value="">—</option>
                {regimes.data.map((r) => (
                  <option key={r.code} value={r.code}>
                    {r.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1">
              {t("taxes.direction")}
              <select name="direction" defaultValue={sp.direction ?? "sale"} className="input">
                <option value="sale">{t("taxes.scopes.sale")}</option>
                <option value="purchase">{t("taxes.scopes.purchase")}</option>
              </select>
            </label>
            <label className="flex flex-col gap-1">
              {t("accounting.date")}
              <input type="date" name="date" defaultValue={sp.date} className="input" />
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" name="included" defaultChecked={sp.included === "on"} /> {t("taxes.included")}
            </label>
            <ConfirmButton className="btn-primary">{t("taxes.compute")}</ConfirmButton>
          </form>
          {simError ? <ApiErrorState error={simError} /> : null}
          {sim && (
            <dl className="mt-3 grid max-w-xl grid-cols-3 gap-3 text-sm">
              {(["base", "tax", "total"] as const).map((k) => (
                <div key={k}>
                  <dt className="text-muted">{t(`taxes.${k}`)}</dt>
                  <dd className="text-lg font-semibold tabular-nums">{money(sim.totals[k])}</dd>
                </div>
              ))}
              {sim.by_tax.map((b) => (
                <div key={b.code} className="col-span-3 text-muted">
                  {b.name} ({Number(b.rate)}) : {money(b.amount)} {b.account && `→ ${b.account}`}
                </div>
              ))}
            </dl>
          )}
        </section>
        <section aria-label={t("taxes.list")}>
          <div className="mb-2 flex items-center gap-3">
            <h2 className="text-lg font-semibold">{t("taxes.list")}</h2>
            <a href={sp.all === "1" ? "/taxes" : "/taxes?all=1"} className="text-sm text-brand hover:underline">
              {sp.all === "1" ? t("taxes.hideArchived") : t("taxes.showArchived")}
            </a>
          </div>
          <table className="w-full rounded border border-line bg-surface text-sm">
            <thead className="text-muted">
              <tr>
                <th className="p-2 text-start">{t("taxes.tax")}</th>
                <th className="p-2 text-start">{t("taxes.kind")}</th>
                <th className="p-2 text-start">{t("taxes.rate")}</th>
                <th className="p-2 text-start">{t("taxes.history")}</th>
                <th className="p-2 text-start">{t("taxes.accounts")}</th>
                <th className="p-2 text-start" />
              </tr>
            </thead>
            <tbody>
              {taxes.data.map((x) => (
                <tr key={x.id} className="border-t border-line align-top">
                  <td className="p-2">
                    <span className="font-medium">{x.name}</span> <span className="text-muted">{x.code}</span>
                    {!x.is_active && <Badge tone="info">{t("finance.archived")}</Badge>}
                  </td>
                  <td className="p-2">
                    {t(`taxes.kinds.${x.kind}`)}
                    {x.withholding ? ` · ${t("taxes.withholding")}` : ""}
                  </td>
                  <td className="p-2 tabular-nums">{x.rate !== null ? Number(x.rate) : "—"}</td>
                  <td className="p-2 text-muted">
                    {x.rates
                      .map((r) => `${Number(r.value)} (${r.valid_from}${r.valid_until ? ` → ${r.valid_until}` : ""})`)
                      .join(" · ")}
                  </td>
                  <td className="p-2">{[x.account_sale, x.account_purchase].filter(Boolean).join(" / ")}</td>
                  <td className="p-2">
                    {manage && x.is_active && (
                      <SubmitForm action={addRate} label={t("taxes.addRate")} tone="secondary">
                        <input type="hidden" name="id" value={x.id} />
                        <Field name="value" label={t("taxes.rate")} inputMode="decimal" required />
                        <Field name="valid_from" type="date" label={t("taxes.validFrom")} required />
                      </SubmitForm>
                    )}
                    {manage && (
                      <SubmitForm
                        action={toggleTax}
                        label={x.is_active ? t("finance.archive") : t("finance.restore")}
                        tone="secondary"
                      >
                        <input type="hidden" name="id" value={x.id} />
                        <input type="hidden" name="action" value={x.is_active ? "archive" : "restore"} />
                      </SubmitForm>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        {manage && (
          <SubmitForm action={createTax} label={t("taxes.create")}>
            <input type="hidden" name="entity_id" value={entity.id} />
            <Field name="code" label={t("taxes.code")} required />
            <Field name="name" label={t("accounting.name")} required />
            <Select
              name="kind"
              label={t("taxes.kind")}
              options={["percent", "percent_of_tax", "fixed"].map((k) => ({
                value: k,
                label: t(`taxes.kinds.${k}`),
              }))}
            />
            <Select
              name="scope"
              label={t("taxes.direction")}
              options={["both", "sale", "purchase"].map((k) => ({ value: k, label: t(`taxes.scopes.${k}`) }))}
            />
            <Field name="value" label={t("taxes.rate")} inputMode="decimal" />
            <Field name="valid_from" type="date" label={t("taxes.validFrom")} />
            <Field name="account_sale" label={t("taxes.accountSale")} />
            <Field name="account_purchase" label={t("taxes.accountPurchase")} />
            <Field name="report_tag" label={t("taxes.reportTag")} />
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" name="cascade" /> {t("taxes.cascade")}
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" name="withholding" /> {t("taxes.withholding")}
            </label>
          </SubmitForm>
        )}
      </div>
    </>
  );
}
