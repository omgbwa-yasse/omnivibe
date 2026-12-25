import type { Metadata } from "next";
import Link from "next/link";
import { FileDown } from "lucide-react";

import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { billingPortal, request, type BillingPortal, type BillingPayment, type Me } from "@/lib/api";

import { AccountForm, PayForm, SubscribeForm } from "./portal-forms";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("billing.title") };
}

const TONE = { open: "warning", paid: "success", void: "neutral" } as const;

/** Module 124 — customer portal: account, subscription, invoices and payment. */
export default async function BillingPage({ searchParams }: { searchParams: Promise<{ payment?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let portal: BillingPortal;
  let me: Me;
  let returned: BillingPayment | null = null;
  try {
    if (sp.payment) {
      // Back from the provider: the server checks the payment with the provider itself (never the browser).
      returned = await request<BillingPayment>(
        "POST",
        `/billing/payments/${encodeURIComponent(sp.payment)}/return`,
      ).catch(() => null);
    }
    [portal, me] = await Promise.all([billingPortal(), request<Me>("GET", "/auth/me")]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string, cur: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: cur }).format(Number(v));
  const date = (d: string | null) =>
    d ? new Intl.DateTimeFormat(intl, { dateStyle: "medium" }).format(new Date(d)) : "—";
  const sub = portal.subscription;
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("billing.title") }]}
        actions={
          me.is_superuser ? (
            <Link href="/billing/admin" className="btn-secondary">
              {t("billing.admin.title")}
            </Link>
          ) : undefined
        }
      />
      <div className="grid gap-4 p-4">
        {returned && (
          <div role="status" className="card p-3 text-sm">
            {t(`billing.return.${returned.status}`, { defaultValue: returned.status })}
          </div>
        )}
        <section className="card p-4" aria-labelledby="b-acc">
          <h2 id="b-acc" className="mb-3 text-lg font-semibold">
            {t("billing.account")} — {portal.organisation.name}
          </h2>
          <AccountForm account={portal.account} />
        </section>
        {portal.account && (
          <section className="card p-4" aria-labelledby="b-sub">
            <h2 id="b-sub" className="mb-2 text-lg font-semibold">
              {t("billing.subscription")}
            </h2>
            {sub && (
              <p className="mb-3 flex flex-wrap items-center gap-2 text-sm">
                <span className="font-medium">{sub.plan_name}</span>
                <Badge tone={sub.status === "active" || sub.status === "trialing" ? "success" : "warning"}>
                  {t(`billing.status.${sub.status}`)}
                </Badge>
                <span>
                  {sub.seats} {t("billing.seats").toLowerCase()} ·{" "}
                  {sub.status === "trialing"
                    ? t("billing.trialUntil", { date: date(sub.trial_ends_at) })
                    : t("billing.periodEnd", { date: date(sub.current_period_end) })}
                </span>
              </p>
            )}
            <SubscribeForm portal={portal} />
          </section>
        )}
        {portal.account && (
          <section className="card p-4" aria-labelledby="b-inv">
            <h2 id="b-inv" className="mb-3 text-lg font-semibold">
              {t("billing.invoices")}
            </h2>
            {(portal.invoices ?? []).length === 0 ? (
              <EmptyState title={t("billing.noInvoice")} />
            ) : (
              <ul className="divide-y divide-line">
                {(portal.invoices ?? []).map((inv) => (
                  <li key={inv.id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
                    <span className="font-mono">{inv.number}</span>
                    <span>{date(inv.issued_on)}</span>
                    <span className="font-medium tabular-nums">{money(inv.total, inv.currency)}</span>
                    <Badge tone={TONE[inv.status]}>{t(`billing.invoice.${inv.status}`)}</Badge>
                    {inv.status === "open" && (
                      <span className="text-muted">{t("billing.dueOn", { date: date(inv.due_on) })}</span>
                    )}
                    <a href={`/billing/invoices/${inv.id}`} className="ms-auto text-brand hover:underline">
                      <FileDown className="inline size-4" aria-hidden /> PDF
                    </a>
                    {inv.status === "open" && <PayForm invoiceId={inv.id} gateways={portal.gateways ?? []} />}
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}
      </div>
    </>
  );
}
