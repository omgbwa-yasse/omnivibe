import type { Metadata } from "next";
import Link from "next/link";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { batchesOf } from "@/lib/payments";

import { createBatch } from "../actions";
import { STATUS_TONE } from "../status";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payments.batches") };
}

/** Module 28 — F06 batches of payments confirmed together. */
export default async function BatchesPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let list;
  try {
    list = await batchesOf(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency, maximumFractionDigits: 0 }).format(
      Number(v),
    );
  const create = (
    <SubmitForm action={createBatch} label={t("payments.newBatch")}>
      <input type="hidden" name="entity_id" value={entity.id} />
      <Field name="label" label={t("payments.label")} required defaultValue={t("payments.batchDefault")} />
      <Field name="date" type="date" label={t("payments.date")} defaultValue={new Date().toISOString().slice(0, 10)} />
    </SubmitForm>
  );
  return (
    <>
      <ControlPanel crumbs={[{ label: t("payments.title"), href: "/payments" }, { label: t("payments.batches") }]}>
        {create}
      </ControlPanel>
      <div className="flex flex-col gap-4 p-4">
        {list.data.length === 0 ? (
          <EmptyState title={t("payments.noBatch")} action={create} />
        ) : (
          <ul className="card divide-y divide-line text-sm">
            {list.data.map((b) => (
              <li key={b.id} className="flex flex-wrap items-center gap-3 p-3">
                <Link href={`/payments/batches/${b.id}`} className="font-medium text-brand hover:underline">
                  {b.number} — {b.label}
                </Link>
                <span className="text-muted">{new Date(b.date).toLocaleDateString(intl)}</span>
                <Badge tone={STATUS_TONE[b.status]}>{t(`payments.batchStatus.${b.status}`)}</Badge>
                <span className="ml-auto tabular-nums">
                  {t("payments.batchCount", { count: b.count })} · {money(b.total)}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
