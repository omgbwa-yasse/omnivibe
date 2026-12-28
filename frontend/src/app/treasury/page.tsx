import type { Metadata } from "next";
import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { formatDate } from "@/lib/labels";
import { currentEntity } from "@/lib/entity";
import { cashAccountsOf, categoriesOf, transfersOf, treasuryPosition } from "@/lib/finance";

import { createCashAccount, decideTransfer, recordMovement, requestTransfer } from "./actions";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("treasury.title") };
}

/** Module 27 — position (R01), forecast (R02), movement entry (F02), transfers (F03), accounts (F01). */
export default async function TreasuryPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  const load = async () => {
    const [pos, accounts, cats, pending] = await Promise.all([
      treasuryPosition(entity.id),
      cashAccountsOf(entity.id),
      categoriesOf(entity.id),
      transfersOf(entity.id, "pending"),
    ]);
    const can = (p: string) => pos.can.includes(`treasury.${p}`);
    const money = (v: string, currency: string) =>
      new Intl.NumberFormat(intl, { style: "currency", currency }).format(Number(v));
    const accountOptions = accounts.data.map((a) => ({ value: a.id, label: `${a.name} (${a.currency})` }));
    return { pos, accounts, cats, pending, can, money, accountOptions };
  };
  let loaded: Awaited<ReturnType<typeof load>>;
  try {
    loaded = await load();
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const { pos, accounts, cats, pending, can, money, accountOptions } = loaded;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("treasury.title") }]} />
      <div className="flex flex-col gap-6 p-4">
        <nav className="flex flex-wrap gap-1" aria-label="Add-ons">
          <AddonLink addon="treasury_forecast" href="/apps/treasury_forecast" label="Prévision à 13 semaines" />
        </nav>
        <section aria-label={t("treasury.position")}>
          <h2 className="mb-2 text-lg font-semibold">{t("treasury.position")}</h2>
          {pos.accounts.length === 0 ? (
            <EmptyState title={t("treasury.noAccount")} />
          ) : (
            <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {pos.accounts.map((a) => (
                <li key={a.id} className="rounded border border-line bg-surface p-3">
                  <Link href={`/treasury/${a.id}`} className="font-medium text-brand hover:underline">
                    {a.name}
                  </Link>
                  <p className="text-sm text-muted">{t(`treasury.kinds.${a.kind}`)}</p>
                  <p className="text-xl font-semibold tabular-nums">{money(a.balance, a.currency)}</p>
                  {a.unreconciled > 0 && (
                    <Badge tone="warning">{t("treasury.toReconcile", { count: a.unreconciled })}</Badge>
                  )}
                </li>
              ))}
            </ul>
          )}
          <p className="mt-2 text-sm text-muted">
            {Object.entries(pos.totals)
              .map(([c, v]) => money(v, c))
              .join(" · ")}
            {pos.forecast.length > 0 &&
              ` — ${t("treasury.forecast")} : ${pos.forecast.map((f) => `${f.days} j ${money(f.flow, entity.currency)}`).join(", ")}`}
          </p>
        </section>

        <div className="flex flex-wrap items-center gap-2">
          {can("record_movements") && accounts.data.length > 0 && (
            <>
              <SubmitForm action={recordMovement} label={t("treasury.newMovement")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <Select name="account_id" label={t("treasury.account")} required options={accountOptions} />
                <Select
                  name="direction"
                  label={t("treasury.direction")}
                  options={[
                    { value: "in", label: t("treasury.in") },
                    { value: "out", label: t("treasury.out") },
                  ]}
                />
                <Field name="amount" label={t("accounting.amount")} inputMode="decimal" required />
                <Field name="date" type="date" label={t("accounting.date")} />
                <Field name="label" label={t("accounting.label")} required />
                <Select
                  name="category"
                  label={t("treasury.category")}
                  placeholder="—"
                  options={cats.data.map((c) => ({ value: c.code, label: c.label }))}
                />
                <Field name="counterparty" label={t("treasury.counterparty")} />
                <Field name="reference" label={t("accounting.reference")} />
              </SubmitForm>
            </>
          )}
          {can("record_movements") && accounts.data.length > 1 && (
            <>
              <SubmitForm tone="secondary" action={requestTransfer} label={t("treasury.transfer")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <Select name="source_id" label={t("treasury.from")} required options={accountOptions} />
                <Select name="target_id" label={t("treasury.to")} required options={accountOptions} />
                <Field name="amount" label={t("accounting.amount")} inputMode="decimal" required />
                <Field name="date" type="date" label={t("accounting.date")} />
                <Field name="rate" label={t("accounting.rate")} inputMode="decimal" hint={t("treasury.rateHint")} />
                <Field name="label" label={t("accounting.label")} />
              </SubmitForm>
            </>
          )}
          {can("admin") && (
            <>
              <SubmitForm tone="secondary" action={createCashAccount} label={t("treasury.newAccount")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <Field name="code" label={t("taxes.code")} required />
                <Field name="name" label={t("accounting.name")} required />
                <Select
                  name="kind"
                  label={t("accounting.kind")}
                  options={["bank", "cash", "mobile_money"].map((k) => ({ value: k, label: t(`treasury.kinds.${k}`) }))}
                />
                <Field
                  name="currency"
                  label={t("accounting.currency")}
                  defaultValue={entity.currency}
                  maxLength={3}
                  required
                />
                <Field name="institution" label={t("treasury.institution")} />
                <Field name="account_number" label={t("treasury.number")} />
                <Field name="opening_balance" label={t("treasury.openingBalance")} inputMode="decimal" />
                <Field name="opening_date" type="date" label={t("treasury.openingDate")} />
                <Field name="overdraft_limit" label={t("treasury.overdraft")} inputMode="decimal" />
                <Field name="ledger_account" label={t("treasury.ledgerAccount")} />
              </SubmitForm>
            </>
          )}
        </div>
        {pending.data.length > 0 && (
          <section aria-labelledby="pending" className="card p-4">
            <h2 id="pending" className="mb-2 text-lg font-semibold">
              {t("treasury.pendingTransfers")} ({pending.data.length})
            </h2>
            <ul className="flex flex-col gap-2 text-sm">
              {pending.data.map((tr) => (
                <li key={tr.id} className="flex flex-wrap items-center gap-3">
                  <Badge tone="warning">{t("treasury.pending")}</Badge>
                  {formatDate(tr.date, intl)} · {tr.source} → {tr.target} ·{" "}
                  <strong className="tabular-nums">{money(tr.amount, entity.currency)}</strong> · {tr.label}
                  {can("approve_transfers") && (
                    <>
                      <SubmitForm action={decideTransfer} label={t("treasury.approve")}>
                        <input type="hidden" name="id" value={tr.id} />
                        <input type="hidden" name="action" value="approve" />
                      </SubmitForm>
                      <SubmitForm action={decideTransfer} label={t("treasury.reject")} tone="secondary">
                        <input type="hidden" name="id" value={tr.id} />
                        <input type="hidden" name="action" value="reject" />
                        <Field name="reason" label={t("treasury.reason")} required />
                      </SubmitForm>
                    </>
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </>
  );
}
