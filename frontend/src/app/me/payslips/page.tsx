import type { Metadata } from "next";
import { CheckCircle2, FileDown } from "lucide-react";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { request } from "@/lib/api";

export const metadata: Metadata = { title: "Mes bulletins de paie" };

type Slip = { id: string; month: string; payment_date: string; gross: string; net: string; read_at: string | null };
type Summary = { year: number; payslips: number; gross: string; net: string; deductions: string; taxes: string };

const money = (v: string) => `${Math.round(Number(v)).toLocaleString("fr-FR")} FCFA`;
const month = (ym: string) => new Date(`${ym}-15`).toLocaleDateString("fr-FR", { month: "long", year: "numeric" });

/** Add-on payroll_portal: the employee's own closed payslips and year-to-date figures. */
export default async function MyPayslips({ searchParams }: { searchParams: Promise<{ year?: string }> }) {
  const sp = await searchParams;
  const year = Number(sp.year) || new Date().getFullYear();
  let slips: Slip[], sum: Summary, who: string | null;
  try {
    const [l, s] = await Promise.all([
      request<{ employee: string; data: Slip[] }>("GET", "/payroll_portal/me/payslips"),
      request<Summary>("GET", `/payroll_portal/me/summary?year=${year}`),
    ]);
    slips = l.data;
    who = l.employee;
    sum = s;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!who) return <ApiErrorState error="Aucun dossier salarié n'est rattaché à votre compte." />;
  const years = [...new Set(slips.map((s) => Number(s.month.slice(0, 4))))].sort((a, b) => b - a);
  return (
    <>
      <ControlPanel crumbs={[{ label: "Mon espace", href: "/me" }, { label: "Mes bulletins" }]} />
      <div className="flex flex-col gap-4 p-4">
        <section className="card p-4" aria-labelledby="ytd">
          <div className="flex flex-wrap items-center gap-2">
            <h1 id="ytd" className="text-xl font-medium">
              {who} — cumuls {year}
            </h1>
            <nav aria-label="Année" className="ms-auto flex gap-1">
              {(years.length ? years : [year]).map((y) => (
                <a
                  key={y}
                  href={`/me/payslips?year=${y}`}
                  className={y === year ? "btn-primary h-8" : "btn-secondary h-8"}
                >
                  {y}
                </a>
              ))}
            </nav>
          </div>
          <dl className="mt-3 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
            {[
              ["Bulletins", String(sum.payslips)],
              ["Brut cumulé", money(sum.gross)],
              ["Net cumulé", money(sum.net)],
              ["Impôts retenus", money(sum.taxes)],
            ].map(([k, v]) => (
              <div key={k} className="rounded border border-line p-3">
                <dt className="text-xs text-muted">{k}</dt>
                <dd className="text-lg font-medium tabular-nums">{v}</dd>
              </div>
            ))}
          </dl>
        </section>
        <section className="card overflow-x-auto" aria-label="Bulletins">
          {slips.length === 0 ? (
            <EmptyState title="Aucun bulletin clos pour le moment." />
          ) : (
            <table className="w-full text-sm">
              <thead className="bg-gray-50 text-xs text-muted dark:bg-gray-900">
                <tr>
                  {["Mois", "Payé le", "Brut", "Net", ""].map((h, i) => (
                    <th key={i} scope="col" className="px-3 py-2 text-start font-medium">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {slips.map((s) => (
                  <tr key={s.id} className="border-t border-line">
                    <td className="px-3 py-2 font-medium capitalize">{month(s.month)}</td>
                    <td className="px-3 py-2">{new Date(s.payment_date).toLocaleDateString("fr-FR")}</td>
                    <td className="px-3 py-2 tabular-nums">{money(s.gross)}</td>
                    <td className="px-3 py-2 font-medium tabular-nums">{money(s.net)}</td>
                    <td className="px-3 py-1 text-end">
                      <a href={`/me/payslips/file?id=${s.id}`} className="btn-secondary h-8">
                        <FileDown className="size-4" aria-hidden /> Télécharger
                      </a>
                      {s.read_at && (
                        <CheckCircle2 className="ms-2 inline size-4 text-success-text" aria-label="Déjà consulté" />
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </>
  );
}
