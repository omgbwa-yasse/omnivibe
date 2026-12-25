import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";

export const metadata: Metadata = { title: "Bulletins par email" };

type Row = {
  payslip: string;
  employee: string;
  address: string;
  state: "sent" | "failed" | "pending";
  sent_at: string | null;
  error: string;
};
const STATE = {
  sent: ["Envoyé", "text-success"],
  failed: ["Échec", "text-danger"],
  pending: ["À envoyer", "text-muted"],
} as const;

/** Add-on payroll_payslip_email: each payslip sent as a password-protected PDF. */
export default async function PayslipEmailPage({ searchParams }: { searchParams: Promise<{ period?: string }> }) {
  const { period = "" } = await searchParams;
  let d: { period: { id: string; label: string; status: string }; items: Row[]; can_send: boolean };
  try {
    d = await request("GET", `/payroll_payslip_email/periods/${encodeURIComponent(period)}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/payroll/email?period=${d.period.id}`;
  const left = d.items.filter((r) => r.state !== "sent" && r.address).length;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Paie", href: "/payroll" },
          { label: d.period.label, href: `/payroll/period?id=${d.period.id}` },
          { label: "Envoi par email" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">Bulletins {d.period.label} par email</h1>
          {d.can_send && (
            <span className="ml-auto flex gap-2">
              {left > 0 && (
                <AddonButton
                  path={`/payroll_payslip_email/periods/${d.period.id}/send`}
                  page={page}
                  label={`Envoyer ${left} bulletin(s)`}
                  ok="Envoi terminé."
                  primary
                />
              )}
              <AddonButton
                path={`/payroll_payslip_email/periods/${d.period.id}/send`}
                page={page}
                label="Tout renvoyer"
                fields={{ resend: "true" }}
                ok="Envoi terminé."
              />
            </span>
          )}
        </div>
        <p className="text-sm text-muted">
          Chaque PDF est protégé par un mot de passe propre au salarié. Le message lui indique lequel.
        </p>
        {d.period.status !== "closed" && <p className="text-warning">La paie doit être clôturée avant l&apos;envoi.</p>}
        <ul className="flex flex-col gap-1">
          {d.items.map((r) => (
            <li key={r.payslip} className="card flex flex-wrap items-baseline gap-x-3 p-3 text-sm">
              <span className="min-w-48 flex-1 font-medium">{r.employee}</span>
              <span className="text-muted">{r.address || "pas d'adresse"}</span>
              <span className={STATE[r.state][1]}>{STATE[r.state][0]}</span>
              {r.error && <span className="w-full text-xs text-danger">{r.error}</span>}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
