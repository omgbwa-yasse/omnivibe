import type { Metadata } from "next";
import Link from "next/link";

import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { contactsOf, methodsOf, paymentsOf } from "@/lib/payments";

import { createPayment } from "./actions";
import { PaymentFields } from "./form";
import { STATUS_TONE } from "./status";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payments.title") };
}

type Search = { view?: string };
const VIEWS = {
  pending: { status: "pending" },
  in: { direction: "in" },
  out: { direction: "out" },
  all: {},
} as const;

/** Module 28 — payments journal: what is waiting for confirmation first, then receipts and disbursements. */
export default async function PaymentsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const view = (sp.view && sp.view in VIEWS ? sp.view : "pending") as keyof typeof VIEWS;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let list, methods, contacts;
  try {
    [list, methods, contacts] = await Promise.all([
      paymentsOf(entity.id, VIEWS[view]),
      methodsOf(entity.id),
      contactsOf(entity.id).catch(() => ({ data: [] })),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string, cur: string) =>
    new Intl.NumberFormat(intl, {
      style: "currency",
      currency: cur || entity.currency,
      maximumFractionDigits: 0,
    }).format(Number(v));
  const active = methods.data.filter((m) => m.is_active);
  const methodName = Object.fromEntries(methods.data.map((m) => [m.id, m.name]));
  const partyName = Object.fromEntries(contacts.data.map((c) => [c.id, c.name]));
  const form = (direction: "in" | "out") => (
    <SubmitForm
      action={createPayment}
      tone={direction === "in" ? "primary" : "secondary"}
      label={t(direction === "in" ? "payments.newIn" : "payments.newOut")}
    >
      <PaymentFields t={t} entity={entity.id} direction={direction} methods={active} contacts={contacts.data} />
    </SubmitForm>
  );

  return (
    <>
      <ControlPanel crumbs={[{ label: t("payments.title") }]}>
        {active.length > 0 && (
          <>
            {form("in")}
            {form("out")}
          </>
        )}
        <Link href="/payments/batches" className="btn-secondary h-9">
          {t("payments.batches")}
        </Link>
        <Link href="/apps/payments" className="btn-secondary h-9">
          {t("payments.indicators")}
        </Link>
      </ControlPanel>
      <div className="flex flex-col gap-4 p-4">
        {active.length === 0 && (
          <EmptyState
            title={t("payments.noMethod")}
            action={
              <Link href="/apps/payments" className="btn-primary">
                {t("payments.configure")}
              </Link>
            }
          />
        )}
        <nav aria-label={t("payments.views")} className="flex flex-wrap gap-2">
          {(Object.keys(VIEWS) as (keyof typeof VIEWS)[]).map((v) => (
            <Link
              key={v}
              href={`/payments?view=${v}`}
              aria-current={view === v ? "page" : undefined}
              className={view === v ? "btn-primary h-8" : "btn-secondary h-8"}
            >
              {t(`payments.view.${v}`)}
            </Link>
          ))}
        </nav>
        {list.data.length === 0 ? (
          <EmptyState title={t(view === "pending" ? "payments.nothingPending" : "payments.empty")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t(`payments.view.${view}`)}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("payments.number")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("payments.date")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("payments.party")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("payments.method")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("payments.amount")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("payments.statusLabel")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {list.data.map((p) => (
                  <tr key={p.id} className="border-b border-line">
                    <th scope="row" className="p-2 text-left font-normal">
                      <Link href={`/payments/${p.id}`} className="font-mono text-xs text-brand hover:underline">
                        {p.number}
                      </Link>
                      {p.label && <div className="text-xs text-muted">{p.label}</div>}
                    </th>
                    <td className="p-2">{new Date(p.date).toLocaleDateString(intl)}</td>
                    <td className="p-2">{(p.party_id && partyName[p.party_id]) || "—"}</td>
                    <td className="p-2">{methodName[p.method_id] ?? "—"}</td>
                    <td
                      className={`p-2 text-right tabular-nums font-medium ${p.direction === "in" ? "text-success-text" : ""}`}
                    >
                      {p.direction === "in" ? "+" : "−"} {money(p.amount, p.currency)}
                    </td>
                    <td className="p-2">
                      <Badge tone={STATUS_TONE[p.status]}>{t(`payments.status.${p.status}`)}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
