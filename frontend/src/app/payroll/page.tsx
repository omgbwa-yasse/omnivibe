import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { me, money } from "@/lib/payroll";

import { PayrollTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payroll.title") };
}

/** F21 — « Mes bulletins »: closed payslips of the user, with the PDF. */
export default async function MyPayslipsPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data;
  try {
    data = await me(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("payroll.title") }]} />
      <PayrollTabs current="/payroll" />
      <div className="p-4">
        {!data.employee ? (
          <EmptyState title={t("payroll.noFile")} />
        ) : data.payslips.length === 0 ? (
          <EmptyState title={t("payroll.noPayslip")} />
        ) : (
          <section aria-labelledby="mine" className="card p-4">
            <h2 id="mine" className="mb-2 text-lg font-semibold">
              {t("payroll.myPayslips")}
            </h2>
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-1.5">{t("payroll.month")}</th>
                  <th className="p-1.5">{t("payroll.number")}</th>
                  <th className="p-1.5 text-right">{t("payroll.gross")}</th>
                  <th className="p-1.5 text-right">{t("payroll.net")}</th>
                  <th className="p-1.5" />
                </tr>
              </thead>
              <tbody className="divide-y divide-line tabular-nums">
                {data.payslips.map((p) => (
                  <tr key={p.id}>
                    <td className="p-1.5">{p.period_label}</td>
                    <td className="p-1.5">
                      <Link className="text-brand underline" href={`/payroll/payslips/${p.id}`}>
                        {p.number}
                      </Link>
                    </td>
                    <td className="p-1.5 text-right">{money(p.gross, intl)}</td>
                    <td className="p-1.5 text-right font-semibold">{money(p.net, intl)}</td>
                    <td className="p-1.5 text-right">
                      <a
                        className="text-brand underline"
                        href={`/payroll/file?path=${encodeURIComponent(`payroll/payslips/${p.id}`)}&as=pdf`}
                      >
                        PDF
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
      </div>
    </>
  );
}
