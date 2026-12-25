import type { TFunction } from "i18next";

import { Field, Select } from "@/components/form";
import type { Method } from "@/lib/payments";

/** Fields of a new payment; `direction` is fixed by the button that opens the form. */
export function PaymentFields({
  t,
  entity,
  direction,
  methods,
  contacts,
}: {
  t: TFunction;
  entity: number;
  direction: "in" | "out";
  methods: Method[];
  contacts: { id: number; name: string }[];
}) {
  return (
    <>
      <input type="hidden" name="entity_id" value={entity} />
      <input type="hidden" name="direction" value={direction} />
      <Field name="amount" label={t("payments.amount")} inputMode="decimal" required autoFocus />
      <Select
        name="method_id"
        label={t("payments.method")}
        required
        defaultValue={methods.find((m) => m.kind === "cash")?.id ?? methods[0]?.id}
        options={methods.map((m) => ({ value: m.id, label: m.name }))}
      />
      <Field name="date" type="date" label={t("payments.date")} defaultValue={new Date().toISOString().slice(0, 10)} />
      <Select
        picker
        name="party_id"
        label={t(direction === "in" ? "payments.payer" : "payments.payee")}
        placeholder={t("common.none")}
        options={contacts.map((c) => ({ value: c.id, label: c.name }))}
      />
      <Field name="label" label={t("payments.label")} />
      <Field name="reference" label={t("payments.reference")} hint={t("payments.referenceHint")} />
      <fieldset className="flex flex-col gap-2 rounded-md border border-line p-3">
        <legend className="px-1 text-sm text-muted">{t("payments.documentSettled")}</legend>
        <Field name="source" label={t("payments.source")} hint={t("payments.sourceHint")} />
        <Field name="source_ref" label={t("payments.sourceRef")} />
        <Field name="doc_label" label={t("payments.docLabel")} />
      </fieldset>
    </>
  );
}
