import type { Metadata } from "next";
import Link from "next/link";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { allocationsOf, contactsOf, methodsOf, paymentDetail } from "@/lib/payments";

import { paymentAction } from "../actions";
import { MobileMoneyPanel } from "./mobile-money";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payments.title") };
}

/** Module 28 — one payment: confirmation (RG02, RG05), documents settled (RG08), receipt (RG09), refund (RG06),
 *  void (RG10). */
export default async function PaymentPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let p, allocations, methods, contacts;
  try {
    [p, allocations, methods, contacts] = await Promise.all([
      paymentDetail(id),
      allocationsOf(entity.id, id),
      methodsOf(entity.id),
      contactsOf(entity.id).catch(() => ({ data: [] })),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, {
      style: "currency",
      currency: p.currency || entity.currency,
      maximumFractionDigits: 0,
    }).format(Number(v));
  const method = methods.data.find((m) => m.id === p.method_id);
  const party = contacts.data.find((c) => c.id === p.party_id)?.name;
  const allowed = new Set(p.allowed_actions ?? []);
  const live = p.status === "pending" || p.status === "confirmed";
  const hidden = (action: string) => (
    <>
      <input type="hidden" name="id" value={p.id} />
      <input type="hidden" name="action" value={action} />
    </>
  );
  const unallocated = Number(p.amount) - Number(p.allocated);
  const facts: [string, React.ReactNode][] = [
    ["payments.direction", t(p.direction === "in" ? "payments.in" : "payments.out")],
    ["payments.date", new Date(p.date).toLocaleDateString(intl)],
    [p.direction === "in" ? "payments.payer" : "payments.payee", party ?? "—"],
    ["payments.method", method?.name ?? "—"],
    ["payments.reference", p.reference || "—"],
    ["payments.fee", money(p.fee)],
    ["payments.receipt", p.receipt_number || "—"],
    ["payments.refunded", money(p.refunded_amount)],
  ];

  return (
    <>
      <ControlPanel crumbs={[{ label: t("payments.title"), href: "/payments" }, { label: p.number }]}>
        <div className="flex flex-wrap gap-2">
          {allowed.has("confirm") && (
            <SubmitForm action={paymentAction} label={t("payments.confirm")} confirm={false}>
              {hidden("confirm")}
              {method?.requires_reference && (
                <Field
                  name="reference"
                  label={t("payments.reference")}
                  hint={t("payments.referenceRequired")}
                  required
                  defaultValue={p.reference}
                />
              )}
            </SubmitForm>
          )}
          {p.receipt_number && (
            <a href={`/payments/${p.id}/receipt`} className="btn-secondary h-9">
              {t("payments.downloadReceipt")}
            </a>
          )}
          {allowed.has("refund") && Number(p.refundable) > 0 && p.status === "confirmed" && (
            <SubmitForm action={paymentAction} tone="secondary" label={t("payments.refund")}>
              {hidden("refund")}
              <Field
                name="amount"
                label={t("payments.amount")}
                inputMode="decimal"
                required
                defaultValue={p.refundable}
                hint={t("payments.refundableHint", { amount: money(p.refundable) })}
              />
              <Field name="reason" label={t("payments.reason")} required />
            </SubmitForm>
          )}
          {(["fail", "cancel", "void"] as const)
            .filter((a) => allowed.has(a))
            .map((a) => (
              <SubmitForm key={a} action={paymentAction} tone="secondary" label={t(`payments.actions.${a}`)}>
                {hidden(a)}
                <p className="text-sm text-muted">{t(`payments.actionHint.${a}`)}</p>
                <Field name="reason" label={t("payments.reason")} required />
              </SubmitForm>
            ))}
        </div>
      </ControlPanel>
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(p.status)}
          steps={flowSteps("payment", String(p.status), (v) => t(`payments.status.${v}`))}
        />
      </div>

      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className={`text-2xl font-semibold tabular-nums ${p.direction === "in" ? "text-success-text" : ""}`}>
            {p.direction === "in" ? "+" : "−"} {money(p.amount)}
          </h1>
          {p.label && <span className="text-muted">{p.label}</span>}
          {p.batch_id && (
            <Link href={`/payments/batches/${p.batch_id}`} className="text-sm text-brand hover:underline">
              {t("payments.inBatch")}
            </Link>
          )}
        </div>
        {p.status_reason && <p className="text-sm text-danger-text">{p.status_reason}</p>}

        <dl className="card grid grid-cols-1 gap-x-6 gap-y-2 p-3 text-sm sm:grid-cols-2">
          {facts.map(([k, v]) => (
            <div key={k} className="flex gap-2">
              <dt className="w-40 shrink-0 text-muted">{t(k)}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>

        <section className="card" aria-labelledby="h-alloc">
          <div className="flex flex-wrap items-center gap-3 p-3">
            <h2 id="h-alloc" className="font-medium">
              {t("payments.documents")}
            </h2>
            <span className="text-sm text-muted">
              {t("payments.allocatedOf", { allocated: money(p.allocated), amount: money(p.amount) })}
            </span>
            {live && unallocated > 0 && (
              <span className="ml-auto">
                <SubmitForm action={paymentAction} tone="secondary" label={t("payments.addDocument")}>
                  {hidden("allocate")}
                  <Field name="source" label={t("payments.source")} hint={t("payments.sourceHint")} required />
                  <Field name="source_ref" label={t("payments.sourceRef")} required />
                  <Field name="label" label={t("payments.docLabel")} />
                  <Field
                    name="amount"
                    label={t("payments.amount")}
                    inputMode="decimal"
                    required
                    defaultValue={String(unallocated)}
                  />
                </SubmitForm>
              </span>
            )}
          </div>
          {allocations.data.length === 0 ? (
            <p className="px-3 pb-3 text-sm text-muted">
              {p.source ? `${p.source} · ${p.source_ref}` : t("payments.noDocument")}
            </p>
          ) : (
            <ul className="divide-y divide-line text-sm">
              {allocations.data.map((a) => (
                <li key={a.id} className="flex flex-wrap items-center gap-3 p-3">
                  <span className="font-medium">{a.label || a.source_ref}</span>
                  <span className="font-mono text-xs text-muted">
                    {a.source} · {a.source_ref}
                  </span>
                  <span className="ml-auto tabular-nums">{money(a.amount)}</span>
                  {live && (
                    <SubmitForm action={paymentAction} tone="secondary" label={t("payments.removeDocument")}>
                      {hidden("unallocate")}
                      <input type="hidden" name="allocation_id" value={a.id} />
                    </SubmitForm>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
        {/* Add-on payments_mobile_money */}
        <MobileMoneyPanel
          entityId={entity.id}
          payment={{ id: Number(p.id), status: p.status, direction: p.direction }}
        />
      </div>
    </>
  );
}
