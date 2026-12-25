import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { formatDateTime } from "@/lib/labels";
import { config, money, periods, recalls } from "@/lib/payroll";

import { createRecall } from "../actions";
import { PayrollTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payroll.tabs.recalls") };
}

/** F14 — recalls: a closed period is never changed; the difference is carried by the open period. */
export default async function RecallsPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, list, refs, emps;
  try {
    [rows, list, refs, emps] = await Promise.all([
      recalls(entity.id),
      periods(entity.id),
      config(entity.id).catch(() => null),
      listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] })),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const closed = list.filter((p) => p.status === "closed");
  const items = (refs?.items ?? []).filter((i) => i.is_active && ["earning", "deduction"].includes(i.kind));
  return (
    <>
      <ControlPanel crumbs={[{ label: t("payroll.title"), href: "/payroll" }, { label: t("payroll.tabs.recalls") }]} />
      <PayrollTabs current="/payroll/recalls" />
      <div className="space-y-4 p-4">
        <section aria-labelledby="new" className="card p-4">
          <h2 id="new" className="mb-2 text-lg font-semibold">
            {t("payroll.newRecall")}
          </h2>
          <p className="mb-2 text-sm text-muted">{t("payroll.recallHint")}</p>
          {closed.length === 0 ? (
            <p className="text-sm text-muted">{t("payroll.noClosedPeriod")}</p>
          ) : (
            <SubmitForm action={createRecall} label={t("payroll.create")}>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                picker
                name="employee_id"
                label={t("payroll.employee")}
                required
                options={emps.data.map((e) => ({ value: e.id, label: `${e.full_name} (${e.number})` }))}
              />
              <Select
                name="origin_id"
                label={t("payroll.originPeriod")}
                required
                options={closed.map((p) => ({ value: p.id, label: p.label }))}
              />
              <Select
                name="item_code"
                label={t("payroll.item")}
                required
                options={items.map((i) => ({ value: i.code, label: `${i.code} — ${i.name}` }))}
              />
              <Field name="quantity" label={t("payroll.correctQuantity")} className="w-24" inputMode="decimal" />
              <Field name="amount" label={t("payroll.correctAmount")} className="w-28" inputMode="decimal" />
              <Field name="reason" label={t("payroll.reason")} required className="w-56" />
            </SubmitForm>
          )}
        </section>
        <section aria-labelledby="list" className="card p-4">
          <h2 id="list" className="mb-2 text-lg font-semibold">
            {t("payroll.tabs.recalls")}
          </h2>
          {rows.length === 0 ? (
            <p className="text-sm text-muted">—</p>
          ) : (
            <ul className="divide-y divide-line text-sm">
              {rows.map((r) => (
                <li key={r.id} className="flex flex-wrap gap-3 py-2">
                  <span className="font-medium">{r.employee_name}</span>
                  <span>
                    {r.origin_label} → {r.target_label}
                  </span>
                  <span className="tabular-nums">
                    {Object.entries(r.differences)
                      .map(([c, d]) => `${c} ${money(d, intl)}`)
                      .join(" · ")}
                  </span>
                  <span className="text-muted">{r.reason}</span>
                  <span className="ml-auto text-muted">{formatDateTime(r.created_at, intl)}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
