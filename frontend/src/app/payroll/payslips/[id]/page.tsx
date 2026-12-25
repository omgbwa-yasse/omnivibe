import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { money, payslip } from "@/lib/payroll";

import { PayrollTabs } from "../../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payroll.payslip") };
}

/** F11 — explainable payslip: every line with its base, rate, amounts and the dated values used. */
export default async function PayslipPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let p;
  try {
    p = await payslip(id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const pdf = `/payroll/file?path=${encodeURIComponent(`payroll/payslips/${p.id}`)}&as=pdf`;
  const used = (trace: (typeof p.lines)[number]["trace"]) =>
    Object.entries(trace.used ?? {})
      .flatMap(([fn, codes]) => codes.map((c) => `${fn}(${c})`))
      .join(", ");
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("payroll.title"), href: "/payroll" },
          { label: t("payroll.tabs.period"), href: `/payroll/period?id=${p.period_id}` },
          { label: `${p.employee_name} — ${p.period_label}` },
        ]}
        actions={
          <a className="btn-secondary h-8" href={pdf}>
            PDF
          </a>
        }
      />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(p.period_status)}
          steps={flowSteps("payPeriod", String(p.period_status), (v) => t(`payroll.status.${v}`))}
        />
      </div>
      <PayrollTabs current="/payroll/period" />
      <div className="space-y-4 p-4">
        <section className="card flex flex-wrap items-center gap-4 p-4 text-sm">
          <span className="text-lg font-semibold">{p.employee_name}</span>
          <span className="text-muted">{p.employee_number}</span>
          {p.kind === "final" && <Badge tone="warning">{t("payroll.final")}</Badge>}
          <span>
            {t("payroll.number")} : {p.number || t("payroll.provisional")}
          </span>
          <span>
            {t("payroll.paidDays")} : {p.paid_days}
          </span>
        </section>
        {p.anomalies.length > 0 && (
          <section className="card p-4 text-sm">
            <ul className="space-y-1">
              {p.anomalies.map((a, i) => (
                <li key={i} className="flex gap-2">
                  <Badge tone={a.blocking ? "danger" : "warning"}>{a.code}</Badge> {a.message}
                </li>
              ))}
            </ul>
          </section>
        )}
        <section className="card overflow-x-auto p-4">
          <table className="w-full min-w-[800px] text-sm">
            <thead className="text-left text-muted">
              <tr>
                <th className="p-1.5">{t("payroll.item")}</th>
                <th className="p-1.5 text-right">{t("payroll.base")}</th>
                <th className="p-1.5 text-right">{t("payroll.rate")}</th>
                <th className="p-1.5 text-right">{t("payroll.earning")}</th>
                <th className="p-1.5 text-right">{t("payroll.deduction")}</th>
                <th className="p-1.5 text-right">{t("payroll.employer")}</th>
                <th className="p-1.5">{t("payroll.trace")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line tabular-nums">
              {p.lines.map((l, i) => (
                <tr key={i} className={l.printable ? "" : "text-muted"}>
                  <td className="p-1.5">
                    <span className="font-mono text-xs text-muted">{l.code}</span> {l.label}
                  </td>
                  <td className="p-1.5 text-right">{money(l.base, intl)}</td>
                  <td className="p-1.5 text-right">{l.rate ? Number(l.rate) : ""}</td>
                  <td className="p-1.5 text-right">{l.kind === "earning" ? money(l.amount, intl) : ""}</td>
                  <td className="p-1.5 text-right">
                    {l.kind !== "earning" && Number(l.amount) ? money(l.amount, intl) : ""}
                  </td>
                  <td className="p-1.5 text-right">
                    {Number(l.employer_amount) ? money(l.employer_amount, intl) : ""}
                  </td>
                  <td className="p-1.5 text-xs text-muted">
                    {l.trace.recall ? t("payroll.recall") : `${l.trace.version ?? ""} ${used(l.trace)}`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <dl className="mt-4 grid max-w-md grid-cols-2 gap-1 text-sm tabular-nums">
            <dt>{t("payroll.gross")}</dt>
            <dd className="text-right">{money(p.gross, intl)}</dd>
            <dt>{t("payroll.deductions")}</dt>
            <dd className="text-right">{money(p.deductions, intl)}</dd>
            <dt className="font-semibold">{t("payroll.net")}</dt>
            <dd className="text-right font-semibold">{money(p.net, intl)}</dd>
            <dt>{t("payroll.employerCharges")}</dt>
            <dd className="text-right">{money(p.employer_charges, intl)}</dd>
          </dl>
          {p.content_hash && <p className="mt-2 break-all font-mono text-xs text-muted">SHA-256 {p.content_hash}</p>}
        </section>
      </div>
    </>
  );
}
