import type { Metadata } from "next";
import Link from "next/link";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { batchDetail, methodsOf, paymentsOf } from "@/lib/payments";

import { batchAction } from "../../actions";
import { STATUS_TONE } from "../../status";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payments.batches") };
}

/** Module 28 — one batch: pending payments added, then confirmed all together (one failure confirms none). */
export default async function BatchPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let b, inBatch, pending, methods;
  try {
    [b, inBatch, pending, methods] = await Promise.all([
      batchDetail(id),
      paymentsOf(entity.id, { batch_id: id }),
      paymentsOf(entity.id, { status: "pending" }),
      methodsOf(entity.id),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency, maximumFractionDigits: 0 }).format(
      Number(v),
    );
  const methodName = Object.fromEntries(methods.data.map((m) => [m.id, m.name]));
  const draft = b.status === "draft";
  const candidates = pending.data.filter((p) => !p.batch_id);
  const allowed = new Set(b.allowed_actions ?? []);
  const hidden = (action: string) => (
    <>
      <input type="hidden" name="id" value={b.id} />
      <input type="hidden" name="action" value={action} />
    </>
  );

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("payments.title"), href: "/payments" },
          { label: t("payments.batches"), href: "/payments/batches" },
          { label: b.number },
        ]}
      >
        <div className="flex flex-wrap gap-2">
          {draft && candidates.length > 0 && (
            <SubmitForm action={batchAction} tone="secondary" label={t("payments.addToBatch")}>
              {hidden("add")}
              <fieldset className="flex max-h-80 flex-col gap-1 overflow-y-auto">
                <legend className="mb-2 text-sm text-muted">{t("payments.addToBatchHint")}</legend>
                {candidates.map((p) => (
                  <label key={p.id} className="flex items-center gap-2 text-sm">
                    <input type="checkbox" name="payment_ids" value={p.id} className="size-4" />
                    <span className="font-mono text-xs">{p.number}</span>
                    <span>{p.label}</span>
                    <span className="ml-auto tabular-nums">
                      {p.direction === "in" ? "+" : "−"} {money(p.amount)}
                    </span>
                  </label>
                ))}
              </fieldset>
            </SubmitForm>
          )}
          {allowed.has("confirm") && (
            <SubmitForm
              action={batchAction}
              label={t("payments.confirmBatch")}
              confirm={t("payments.confirmBatchQuestion", { count: b.count, total: money(b.total) })}
            >
              {hidden("confirm")}
            </SubmitForm>
          )}
          {allowed.has("cancel") && (
            <SubmitForm action={batchAction} tone="secondary" label={t("payments.cancelBatch")}>
              {hidden("cancel")}
              <p className="text-sm text-muted">{t("payments.cancelBatchHint")}</p>
              <Field name="reason" label={t("payments.reason")} required />
            </SubmitForm>
          )}
        </div>
      </ControlPanel>
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(b.status)}
          steps={flowSteps("paymentBatch", String(b.status), (v) => t(`payments.batchStatus.${v}`))}
        />
      </div>
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-lg font-semibold">{b.label}</h1>
          <span className="tabular-nums">
            {t("payments.batchCount", { count: b.count })} · {money(b.total)}
          </span>
        </div>
        {inBatch.data.length === 0 ? (
          <EmptyState title={t("payments.emptyBatch")} />
        ) : (
          <ul className="card divide-y divide-line text-sm">
            {inBatch.data.map((p) => (
              <li key={p.id} className="flex flex-wrap items-center gap-3 p-3">
                <Link href={`/payments/${p.id}`} className="font-mono text-xs text-brand hover:underline">
                  {p.number}
                </Link>
                <span>{p.label}</span>
                <span className="text-muted">{methodName[p.method_id]}</span>
                <Badge tone={STATUS_TONE[p.status]}>{t(`payments.status.${p.status}`)}</Badge>
                <span className="ml-auto tabular-nums">
                  {p.direction === "in" ? "+" : "−"} {money(p.amount)}
                </span>
                {draft && (
                  <SubmitForm action={batchAction} tone="secondary" label={t("payments.removeFromBatch")}>
                    {hidden("remove")}
                    <input type="hidden" name="payment_id" value={p.id} />
                  </SubmitForm>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
