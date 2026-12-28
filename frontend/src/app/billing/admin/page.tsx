import { AddonLink } from "@/components/addon-link";
import type { Metadata } from "next";

import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { billingGateways, billingOperator } from "@/lib/api";

import { GatewayForm, OperatorActions, TransferForm } from "./forms";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("billing.admin.title") };
}

/** Module 124 — operator: payment providers, accounts, open invoices, nightly run. */
export default async function BillingAdminPage() {
  const { t, intl } = await getT();
  let overview: Awaited<ReturnType<typeof billingOperator>>;
  let gateways: Awaited<ReturnType<typeof billingGateways>>;
  try {
    [overview, gateways] = await Promise.all([billingOperator(), billingGateways()]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string, cur: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: cur }).format(Number(v));
  return (
    <>
      <ControlPanel crumbs={[{ label: t("billing.title"), href: "/billing" }, { label: t("billing.admin.title") }]} />
      <div className="grid gap-4 p-4">
        <nav className="flex flex-wrap gap-1" aria-label="Add-ons">
          <AddonLink addon="billing_partners" href="/apps/billing_partners" label="Revendeurs" />
          <AddonLink addon="billing_einvoicing" href="/apps/billing_einvoicing" label="Facturation électronique" />
        </nav>
        <section className="card p-4">
          <OperatorActions />
        </section>
        <section className="card p-4" aria-labelledby="ba-gw">
          <h2 id="ba-gw" className="mb-1 text-lg font-semibold">
            {t("billing.admin.gateways")}
          </h2>
          <p className="mb-3 text-sm text-muted">{t("billing.admin.gatewaysHelp")}</p>
          <div className="flex flex-col gap-4">
            {gateways.available.map((g) => {
              const current = gateways.accounts.find((a) => a.gateway === g.code);
              return (
                <div key={g.code} className="rounded-md border border-line p-3">
                  <p className="mb-2 flex items-center gap-2 font-medium">
                    {g.label}
                    {current?.is_active ? (
                      <Badge tone="success">{t("billing.admin.active")}</Badge>
                    ) : (
                      <Badge>{t("billing.admin.inactive")}</Badge>
                    )}
                    {current?.test_mode && <Badge tone="warning">{t("billing.admin.testMode")}</Badge>}
                  </p>
                  <GatewayForm available={g} current={current} />
                </div>
              );
            })}
          </div>
        </section>
        <section className="card p-4" aria-labelledby="ba-inv">
          <h2 id="ba-inv" className="mb-3 text-lg font-semibold">
            {t("billing.admin.openInvoices")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {overview.open_invoices.map((inv) => (
              <li key={inv.id} className="flex flex-wrap items-center gap-3 py-2">
                <span className="font-mono">{inv.number}</span>
                <span>{inv.account}</span>
                <span className="tabular-nums">{money(inv.total, inv.currency)}</span>
                {inv.dunning_level > 0 && (
                  <Badge tone="danger">{t("billing.admin.reminders", { n: inv.dunning_level })}</Badge>
                )}
                <span className="ms-auto">
                  <TransferForm invoiceId={inv.id} />
                </span>
              </li>
            ))}
          </ul>
        </section>
        <section className="card p-4" aria-labelledby="ba-acc">
          <h2 id="ba-acc" className="mb-3 text-lg font-semibold">
            {t("billing.admin.accounts")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {overview.accounts.map((a) => (
              <li key={a.id} className="flex flex-wrap gap-3 py-2">
                <span className="font-medium">{a.name}</span>
                <span>
                  {a.country} · {a.currency}
                </span>
                {a.subscription && (
                  <span>
                    {a.subscription.plan} · {t(`billing.status.${a.subscription.status}`)} · {a.subscription.seats}
                  </span>
                )}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
