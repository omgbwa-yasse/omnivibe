import type { Metadata } from "next";
import Link from "next/link";
import { Trash2 } from "lucide-react";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { modulesFor } from "@/lib/api";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { formatDate } from "@/lib/labels";
import { config, money, PERIOD_TONE, periodDetail, periods, type PeriodDetail } from "@/lib/payroll";

import {
  acknowledge,
  addVariable,
  deleteVariable,
  fileDeclaration,
  importVariables,
  openPeriod,
  periodAction,
  simulate,
} from "../actions";
import { PayrollTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payroll.tabs.period") };
}

type Search = { id?: string };

/** F07–F13, F16, F18 — the month: variables, calculation, checks, validation, closing, declarations. */
export default async function PeriodPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let list,
    p: PeriodDetail | null = null,
    refs,
    emps;
  try {
    list = await periods(entity.id);
    const chosen = list.find((x) => x.id === sp.id) ?? list[0];
    if (chosen) p = await periodDetail(chosen.id);
    [refs, emps] = await Promise.all([
      config(entity.id).catch(() => null),
      listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] })),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const emailing = (await modulesFor(entity.id).catch(() => [])).some(
    (m) => m.name === "payroll_payslip_email" && m.enabled !== false,
  );
  const canOpen = !list.some((x) => x.status !== "closed");
  const head = (
    <>
      <ControlPanel crumbs={[{ label: t("payroll.title"), href: "/payroll" }, { label: t("payroll.tabs.period") }]}>
        {list.length > 0 && (
          <form className="flex items-end gap-2 text-sm">
            <select name="id" defaultValue={p?.id} className="input h-8" aria-label={t("payroll.month")}>
              {list.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.label} — {t(`payroll.status.${x.status}`)}
                </option>
              ))}
            </select>
            <button className="btn-secondary h-8">{t("payroll.open")}</button>
          </form>
        )}
      </ControlPanel>
      <PayrollTabs current="/payroll/period" />
    </>
  );
  const opener = canOpen && (
    <SubmitForm action={openPeriod} label={t("payroll.openPeriod")} tone="secondary">
      <input type="hidden" name="entity_id" value={entity.id} />
      <Field name="month" type="month" label={t("payroll.month")} required />
    </SubmitForm>
  );
  if (!p)
    return (
      <>
        {head}
        <div className="space-y-4 p-4">
          <EmptyState title={t("payroll.noPeriod")} />
          {opener}
        </div>
      </>
    );
  const can = (a: string) => p.allowed_actions.includes(a);
  const action = (a: string, tone: "primary" | "secondary" = "primary") =>
    can(a) && (
      <SubmitForm
        key={a}
        action={periodAction}
        label={t(`payroll.actions.${a}`)}
        tone={tone}
        confirm={a === "close" ? t("payroll.closeConfirm", { label: p.label }) : undefined}
      >
        <input type="hidden" name="id" value={p.id} />
        <input type="hidden" name="action" value={a} />
      </SubmitForm>
    );
  const blocking = p.anomalies.filter((a) => a.blocking).length;
  const items = (refs?.items ?? []).filter((i) => i.is_active);
  const employees = emps.data.map((e) => ({ value: e.id, label: `${e.full_name} (${e.number})` }));
  const total = (k: "gross" | "net" | "employer_charges") => p.payslips.reduce((s, x) => s + Number(x[k]), 0);
  const file = (path: string, as?: string) => `/payroll/file?path=${encodeURIComponent(path)}${as ? `&as=${as}` : ""}`;

  return (
    <>
      {head}
      <div className="space-y-4 p-4">
        <section className="card flex flex-wrap items-center gap-3 p-4">
          <h2 className="text-lg font-semibold">{p.label}</h2>
          <Badge tone={PERIOD_TONE[p.status]}>{t(`payroll.status.${p.status}`)}</Badge>
          <span className="text-sm text-muted">
            {t("payroll.paymentDate")} : {formatDate(p.payment_date, intl)}
          </span>
          {blocking > 0 && <Badge tone="danger">{t("payroll.blockingCount", { n: blocking })}</Badge>}
          <div className="ml-auto flex flex-wrap gap-2">
            {action("calculate")}
            {action("validate")}
            {action("unvalidate", "secondary")}
            {action("close")}
            {action("distribute", "secondary")}
            {emailing && p.status === "closed" && (
              <Link href={`/payroll/email?period=${p.id}`} className="btn-secondary">
                Envoyer par email
              </Link>
            )}
            {opener}
          </div>
          {p.status === "calculated" && !can("validate") && (
            <p className="w-full text-xs text-muted">{t("payroll.sodHint")}</p>
          )}
        </section>

        <section aria-labelledby="slips" className="card overflow-x-auto p-4">
          <h2 id="slips" className="mb-2 text-lg font-semibold">
            {t("payroll.payslips")} ({p.payslips.length})
          </h2>
          {p.payslips.length === 0 ? (
            <p className="text-sm text-muted">{t("payroll.notCalculated")}</p>
          ) : (
            <table className="w-full min-w-[700px] text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-1.5">{t("payroll.employee")}</th>
                  <th className="p-1.5">{t("payroll.number")}</th>
                  <th className="p-1.5 text-right">{t("payroll.paidDays")}</th>
                  <th className="p-1.5 text-right">{t("payroll.gross")}</th>
                  <th className="p-1.5 text-right">{t("payroll.net")}</th>
                  <th className="p-1.5 text-right">{t("payroll.employerCharges")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line tabular-nums">
                {p.payslips.map((x) => (
                  <tr key={x.id}>
                    <td className="p-1.5">
                      <Link className="text-brand underline" href={`/payroll/payslips/${x.id}`}>
                        {x.employee_name}
                      </Link>
                      {x.kind === "final" && <Badge tone="warning">{t("payroll.final")}</Badge>}
                    </td>
                    <td className="p-1.5">{x.number || "—"}</td>
                    <td className="p-1.5 text-right">{x.paid_days}</td>
                    <td className="p-1.5 text-right">{money(x.gross, intl)}</td>
                    <td className="p-1.5 text-right font-semibold">{money(x.net, intl)}</td>
                    <td className="p-1.5 text-right">{money(x.employer_charges, intl)}</td>
                  </tr>
                ))}
                <tr className="font-semibold">
                  <td className="p-1.5" colSpan={3}>
                    {t("payroll.total")}
                  </td>
                  <td className="p-1.5 text-right">{money(total("gross"), intl)}</td>
                  <td className="p-1.5 text-right">{money(total("net"), intl)}</td>
                  <td className="p-1.5 text-right">{money(total("employer_charges"), intl)}</td>
                </tr>
              </tbody>
            </table>
          )}
        </section>

        {p.anomalies.length > 0 && (
          <section aria-labelledby="anom" className="card p-4">
            <h2 id="anom" className="mb-2 text-lg font-semibold">
              {t("payroll.anomalies")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {p.anomalies.map((a) => (
                <li key={a.id} className="flex flex-wrap items-center gap-3 py-2">
                  <Badge tone={a.blocking ? "danger" : "warning"}>{a.code}</Badge>
                  <span className="font-medium">{a.employee}</span>
                  <span>{a.message}</span>
                  {a.acknowledged ? (
                    <span className="text-muted">✓ {a.note}</span>
                  ) : (
                    !a.blocking &&
                    can("calculate") && (
                      <SubmitForm action={acknowledge} label={t("payroll.acknowledge")} tone="secondary">
                        <input type="hidden" name="id" value={a.id} />
                        <input
                          name="note"
                          required
                          className="input h-8"
                          placeholder={t("payroll.comment")}
                          aria-label={t("payroll.comment")}
                        />
                      </SubmitForm>
                    )
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}

        <div className="grid gap-4 lg:grid-cols-2">
          <section aria-labelledby="vars" className="card p-4">
            <h2 id="vars" className="mb-2 text-lg font-semibold">
              {t("payroll.variables")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {p.variables.map((v) => (
                <li key={v.id} className="flex flex-wrap items-center gap-2 py-1.5">
                  <span className="font-medium">{v.employee_name}</span>
                  <span>
                    {v.item_code} {v.item_name}
                  </span>
                  <span className="tabular-nums">
                    {v.quantity ? `× ${Number(v.quantity)}` : ""} {v.amount ? money(v.amount, intl) : ""}
                  </span>
                  <Badge>{t(`payroll.source.${v.source}`)}</Badge>
                  {can("variables") && ["manual", "import"].includes(v.source) && (
                    <SubmitForm
                      action={deleteVariable}
                      label={<Trash2 className="size-4" role="img" aria-label={t("payroll.deleteVariable")} />}
                      confirm={t("payroll.deleteVariableConfirm", { name: `${v.item_code} — ${v.employee_name}` })}
                      tone="secondary"
                      className="ml-auto inline-flex"
                    >
                      <input type="hidden" name="id" value={v.id} />
                    </SubmitForm>
                  )}
                </li>
              ))}
              {p.variables.length === 0 && <li className="py-1.5 text-muted">—</li>}
            </ul>
            {can("variables") && (
              <>
                <SubmitForm action={addVariable} label={t("payroll.add")} tone="secondary">
                  <input type="hidden" name="period_id" value={p.id} />
                  <Select picker name="employee_id" label={t("payroll.employee")} required options={employees} />
                  <Select
                    name="item_id"
                    label={t("payroll.item")}
                    required
                    options={items.map((i) => ({ value: i.id, label: `${i.code} — ${i.name}` }))}
                  />
                  <Field name="quantity" label={t("payroll.quantity")} className="w-20" inputMode="decimal" />
                  <Field name="amount" label={t("payroll.amount")} className="w-28" inputMode="decimal" />
                  <Field name="note" label={t("payroll.note")} className="w-40" />
                </SubmitForm>
                <SubmitForm action={importVariables} label={t("payroll.import")} tone="secondary">
                  <input type="hidden" name="period_id" value={p.id} />
                  <input
                    type="file"
                    name="file"
                    accept=".csv,text/csv"
                    className="text-xs"
                    aria-label={t("payroll.file")}
                  />
                  <label className="flex items-center gap-1 text-sm">
                    <input type="checkbox" name="dry_run" defaultChecked /> {t("payroll.simulateImport")}
                  </label>
                </SubmitForm>
                <p className="mt-1 text-xs text-muted">{t("payroll.importHint")}</p>
              </>
            )}
          </section>

          <section aria-labelledby="sim" className="card space-y-4 p-4">
            {can("calculate") && (
              <div>
                <h2 id="sim" className="mb-2 text-lg font-semibold">
                  {t("payroll.simulate")}
                </h2>
                <SubmitForm action={simulate} label={t("payroll.simulate")} tone="secondary">
                  <input type="hidden" name="id" value={p.id} />
                  <Select picker name="employee_id" label={t("payroll.employee")} required options={employees} />
                  <Field name="bonus" label={t("payroll.bonus")} className="w-32" inputMode="decimal" />
                </SubmitForm>
              </div>
            )}
            <div>
              <h2 className="mb-2 text-lg font-semibold">{t("payroll.declarations")}</h2>
              {p.declarations.length === 0 ? (
                <p className="text-sm text-muted">{t("payroll.declarationsAtClosing")}</p>
              ) : (
                <ul className="divide-y divide-line text-sm">
                  {p.declarations.map((d) => (
                    <li key={d.id} className="flex flex-wrap items-center gap-3 py-2">
                      <span className="font-medium">{d.code}</span>
                      <span className="text-muted">
                        {t("payroll.dueOn")} {formatDate(d.due_on, intl)}
                      </span>
                      <a className="text-brand underline" href={file(`payroll/declarations/${d.id}`)}>
                        CSV
                      </a>
                      {d.filed_at ? (
                        <Badge tone="success">{t("payroll.filed")}</Badge>
                      ) : (
                        can("distribute") && (
                          <SubmitForm action={fileDeclaration} label={t("payroll.markFiled")} tone="secondary">
                            <input type="hidden" name="id" value={d.id} />
                          </SubmitForm>
                        )
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        </div>
      </div>
    </>
  );
}
