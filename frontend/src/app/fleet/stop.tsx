import Link from "next/link";

import { Field, Select } from "@/components/form";
import { Badge } from "@/components/ui";
import { getT } from "@/i18n/server";
import { REASONS, STATUS_TONE, type DeliveryDetail } from "@/lib/fleet";

import { FleetForm } from "./forms";
import { SignatureField } from "./signature";

/** F11 — one stop of a round: recipient, then "delivered" (proof) or "failed" (reason). */
export async function Stop({ d, signature }: { d: DeliveryDetail; signature: boolean }) {
  const { t } = await getT();
  const can = (a: string) => d.allowed_actions.includes(a);
  return (
    <li className="flex flex-col gap-3 px-4 py-3">
      <div className="flex flex-wrap items-start gap-3">
        <span className="grid size-7 shrink-0 place-items-center rounded-full bg-brand-subtle text-sm font-semibold text-brand">
          {d.sequence}
        </span>
        <div className="min-w-0 flex-1">
          <Link href={`/fleet/deliveries/${d.id}`} className="font-medium text-brand hover:underline">
            {d.number} · {d.recipient_name}
          </Link>
          <p className="text-sm">{d.address}</p>
          <p className="text-sm text-muted">
            {[d.recipient_phone, d.window, t("fleet.packages", { count: d.packages }), d.instructions]
              .filter(Boolean)
              .join(" · ")}
          </p>
        </div>
        <Badge tone={STATUS_TONE[d.status]}>{t(`fleet.deliveryStatus.${d.status}`)}</Badge>
      </div>
      {d.status === "delivered" && d.received_by && (
        <p className="text-sm text-muted">{t("fleet.receivedBy", { name: d.received_by })}</p>
      )}
      {d.status === "failed" && (
        <p className="text-sm text-danger">
          {t(`fleet.reason.${d.failure_reason}`)} {d.failure_note}
        </p>
      )}
      {can("deliver") && (
        <div>
          <div className="mt-3">
            <FleetForm path={`deliveries/${d.id}/deliver`} label={t("fleet.deliver")} primary>
              <Field id={`rb-${d.id}`} name="received_by" required label={t("fleet.form.receivedBy")} />
              <SignatureField />
              {signature && <p className="text-xs text-muted">{t("fleet.signatureRequired")}</p>}
              <Field id={`dn-${d.id}`} name="note" label={t("fleet.form.note")} />
            </FleetForm>
          </div>
        </div>
      )}
      {can("fail") && (
        <div>
          <div className="mt-3">
            <FleetForm path={`deliveries/${d.id}/fail`} label={t("fleet.fail")}>
              <Select
                id={`fr-${d.id}`}
                name="reason"
                required
                label={t("fleet.form.reason")}
                placeholder="—"
                options={REASONS.map((r) => ({ value: r, label: t(`fleet.reason.${r}`) }))}
              />
              <Field id={`fn-${d.id}`} name="note" label={t("fleet.form.note")} />
            </FleetForm>
          </div>
        </div>
      )}
    </li>
  );
}
