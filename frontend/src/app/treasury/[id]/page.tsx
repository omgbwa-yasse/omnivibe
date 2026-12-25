import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { formatDate } from "@/lib/labels";
import { currentEntity } from "@/lib/entity";
import { cashAccount, categoriesOf, movementsOf } from "@/lib/finance";

import { autoReconcile, cancelMovement, closeCashAccount, countCash, importStatement, reconcileLine } from "../actions";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("treasury.title") };
}

/** One treasury account: movements (F02), statement import and reconciliation (F04, F05), cash count (F06). */
export default async function CashAccountPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ offset?: string }>;
}) {
  const { id } = await params;
  const sp = await searchParams;
  const { t, intl } = await getT();
  const load = async () => {
    const [acc, entity] = await Promise.all([cashAccount(id), currentEntity()]);
    if (!entity) return null;
    const query = new URLSearchParams({
      entity: String(entity.id),
      account: acc.code,
      limit: "50",
      offset: sp.offset ?? "0",
    });
    const [moves, cats] = await Promise.all([movementsOf(query), categoriesOf(entity.id)]);
    const can = (p: string) => (acc.can ?? []).includes(`treasury.${p}`);
    const money = (v: string) =>
      new Intl.NumberFormat(intl, { style: "currency", currency: acc.currency }).format(Number(v));
    return { acc, entity, query, moves, cats, can, money };
  };
  let loaded: Awaited<ReturnType<typeof load>>;
  try {
    loaded = await load();
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!loaded) return <EmptyState title={t("org.noEntity")} />;
  const { acc, moves, cats, can, money } = loaded;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("treasury.title"), href: "/treasury" }, { label: acc.name }]}>
        <span className="text-sm text-muted">
          {t(`treasury.kinds.${acc.kind}`)} · {acc.institution} {acc.account_number}
        </span>
      </ControlPanel>
      <div className="flex flex-col gap-6 p-4">
        <p className="flex items-baseline gap-2">
          <span className="text-sm text-muted">{t("treasury.balance")}</span>
          <span className="text-2xl font-semibold tabular-nums">{money(acc.balance)}</span>
        </p>

        {acc.kind !== "cash" && can("reconcile") && (
          <section aria-label={t("treasury.statements")} className="rounded border border-line bg-surface p-3">
            <h2 className="mb-2 text-lg font-semibold">{t("treasury.statements")}</h2>
            <SubmitForm action={importStatement} label={t("treasury.import")}>
              <input type="hidden" name="account_id" value={acc.id} />
              <Field name="file" type="file" accept=".ofx,.qfx,.csv,.txt" label={t("treasury.file")} required />
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" name="dry_run" /> {t("treasury.dryRun")}
              </label>
            </SubmitForm>
            {(acc.unreconciled ?? []).length > 0 && (
              <>
                <div className="mt-3 flex items-center gap-3">
                  <h3 className="font-medium">{t("treasury.unreconciled")}</h3>
                  <SubmitForm action={autoReconcile} label={t("treasury.autoReconcile")} tone="secondary">
                    <input type="hidden" name="id" value={acc.id} />
                  </SubmitForm>
                </div>
                <table className="mt-2 w-full text-sm">
                  <tbody>
                    {(acc.unreconciled ?? []).map((l) => (
                      <tr key={l.id} className="border-t border-line">
                        <td className="p-2">{formatDate(l.date, intl)}</td>
                        <td className="p-2">{l.label}</td>
                        <td className="p-2 text-end tabular-nums">{money(l.amount)}</td>
                        <td className="p-2">
                          <SubmitForm action={reconcileLine} label={t("treasury.createMovement")} tone="secondary">
                            <input type="hidden" name="id" value={l.id} />
                            <Select
                              name="category"
                              label={t("treasury.category")}
                              placeholder="—"
                              options={cats.data.map((c) => ({ value: c.code, label: c.label }))}
                            />
                          </SubmitForm>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            )}
          </section>
        )}

        {acc.kind === "cash" && can("count_cash") && (
          <section aria-label={t("treasury.cashCount")} className="rounded border border-line bg-surface p-3">
            <h2 className="mb-2 text-lg font-semibold">{t("treasury.cashCount")}</h2>
            <SubmitForm action={countCash} label={t("treasury.closeCount")}>
              <input type="hidden" name="id" value={acc.id} />
              {acc.denominations.length > 0 ? (
                acc.denominations.map((d) => (
                  <Field key={d} name={`q_${d}`} type="number" min={0} label={`${money(d)} ×`} className="w-24" />
                ))
              ) : (
                <Field name="counted" label={t("treasury.counted")} inputMode="decimal" required />
              )}
              <Field name="reason" label={t("treasury.differenceReason")} />
            </SubmitForm>
          </section>
        )}

        <section aria-label={t("treasury.movements")}>
          <h2 className="mb-2 text-lg font-semibold">{t("treasury.movements")}</h2>
          {moves.data.length === 0 ? (
            <EmptyState title={t("treasury.noMovement")} />
          ) : (
            <table className="w-full rounded border border-line bg-surface text-sm">
              <thead className="text-muted">
                <tr>
                  <th className="p-2 text-start">{t("accounting.date")}</th>
                  <th className="p-2 text-start">{t("accounting.label")}</th>
                  <th className="p-2 text-start">{t("treasury.category")}</th>
                  <th className="p-2 text-end">{t("accounting.amount")}</th>
                  <th className="p-2 text-start">{t("accounting.state")}</th>
                </tr>
              </thead>
              <tbody>
                {moves.data.map((m) => (
                  <tr key={m.id} className="border-t border-line">
                    <td className="p-2">{formatDate(m.date, intl)}</td>
                    <td className="p-2">
                      {m.label} <span className="text-muted">{m.counterparty}</span>
                    </td>
                    <td className="p-2">{m.category}</td>
                    <td className={`p-2 text-end tabular-nums ${Number(m.amount) < 0 ? "text-danger-text" : ""}`}>
                      {money(m.amount)}
                    </td>
                    <td className="p-2">
                      {m.state === "cancelled" ? (
                        <Badge tone="info">{t("treasury.cancelled")}</Badge>
                      ) : m.reconciled ? (
                        <Badge tone="success">{t("treasury.reconciled")}</Badge>
                      ) : (
                        !m.transfer &&
                        can("record_movements") && (
                          <SubmitForm action={cancelMovement} label={t("treasury.cancel")} tone="secondary">
                            <input type="hidden" name="id" value={m.id} />
                            <Field name="reason" label={t("treasury.reason")} required />
                          </SubmitForm>
                        )
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        {can("admin") && acc.is_active && (
          <SubmitForm action={closeCashAccount} label={t("treasury.closeAccount")} tone="secondary">
            <input type="hidden" name="id" value={acc.id} />
          </SubmitForm>
        )}
      </div>
    </>
  );
}
