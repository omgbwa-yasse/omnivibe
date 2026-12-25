import { DialogSlot } from "@/components/dialog-slot";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import type { FieldRefs, InterventionDetail } from "@/lib/field";

import { ArriveButton, CancelForm, CompleteForm, FailForm, ScheduleForm, StepButton, ValidateForm } from "./forms";

const localDay = (iso: string | null) => (iso ? iso.slice(0, 10) : new Date().toISOString().slice(0, 10));
const localTime = (iso: string | null) => (iso ? new Date(iso).toTimeString().slice(0, 5) : "08:00"); // server time zone; the form sends the browser offset

/** The forms an intervention allows to the current user (allowed_actions of the API). */
export async function ActionPanel({ i, refs }: { i: InterventionDetail; refs: FieldRefs }) {
  const { t } = await getT();
  const can = (a: InterventionDetail["allowed_actions"][number]) => i.allowed_actions.includes(a);
  const type = refs.types.find((x) => x.id === i.type_id);
  const block = "flex flex-col gap-3 border-t border-line pt-4 first:border-0 first:pt-0";
  if (i.allowed_actions.length === 0) return null;
  // parts can be linked to a stock product (add-on field_service_stock); the list is optional
  const products = can("complete")
    ? await request<{ data: { id: string; name: string; code: string }[] }>(
        "GET",
        `/products/items?entity=${i.entity_id}&kind=product&limit=200`,
      )
        .then((r) => r.data.map((p) => ({ value: p.id, label: p.code ? `${p.code} — ${p.name}` : p.name })))
        .catch(() => [])
    : [];
  return (
    <div className="flex flex-col gap-4">
      {can("start_travel") && (
        <div className={block}>
          <StepButton id={i.id} action="start-travel" label={t("field.startTravel")} number={i.number} />
        </div>
      )}
      {can("arrive") && (
        <div className={block}>
          <ArriveButton id={i.id} number={i.number} />
        </div>
      )}
      {can("complete") && (
        <div className={block}>
          <h3 className="font-medium">{t("field.finish")}</h3>
          <CompleteForm
            id={i.id}
            number={i.number}
            products={products}
            checklist={i.checklist}
            requiresSignature={type?.requires_signature ?? true}
          />
        </div>
      )}
      {can("schedule") && (
        <div className={block}>
          <h3 className="font-medium">{i.status === "requested" ? t("field.schedule") : t("field.reschedule")}</h3>
          <ScheduleForm
            id={i.id}
            day={localDay(i.scheduled_start ?? i.wanted_by)}
            technicians={refs.technicians
              .filter((x) => x.is_active)
              .map((x) => ({
                value: x.user_id,
                label: x.skills.length ? `${x.name} (${x.skills.join(", ")})` : x.name,
              }))}
            current={{ technician: i.technician_id, time: localTime(i.scheduled_start) }}
          />
        </div>
      )}
      {can("validate") && (
        <div className={block}>
          <ValidateForm id={i.id} />
        </div>
      )}
      {can("fail_visit") && (
        <div className={block}>
          <DialogSlot label={t("field.failVisit")} icon={false} tone="secondary">
            <FailForm id={i.id} reasons={refs.reasons.map((r) => ({ value: r.id, label: r.label }))} />
          </DialogSlot>
        </div>
      )}
      {can("cancel") && (
        <div className={block}>
          <DialogSlot label={t("field.cancel")} icon={false} tone="secondary">
            <CancelForm id={i.id} />
          </DialogSlot>
        </div>
      )}
    </div>
  );
}
