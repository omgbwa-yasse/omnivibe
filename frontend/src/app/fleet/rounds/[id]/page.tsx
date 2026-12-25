import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { deliveries, fleetRefs, fleetRound, type DeliveryRow, type FleetRefs, type RoundDetail } from "@/lib/fleet";
import { formatDate } from "@/lib/labels";

import { FleetForm } from "../../forms";
import { Stop } from "../../stop";
import { FleetTabs } from "../../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.round") };
}

/** F10–F11 — one round: load against capacity, ordered stops, departure and return. */
export default async function RoundPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let r: RoundDetail;
  let refs: FleetRefs;
  let pending: DeliveryRow[] = [];
  try {
    r = await fleetRound(id);
    refs = await fleetRefs(r.entity_id);
    if (r.allowed_actions.includes("add")) pending = (await deliveries(r.entity_id, "pending", r.date)).data;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (a: string) => r.allowed_actions.includes(a);
  const over = r.capacity_kg != null && Number(r.weight_kg) > r.capacity_kg;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("fleet.title"), href: "/fleet" },
          { label: t("fleet.tabs.rounds"), href: "/fleet/rounds" },
          { label: r.number },
        ]}
      />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(r.status)}
          steps={flowSteps("round", String(r.status), (v) => t(`fleet.roundStatus.${v}`))}
        />
      </div>
      <FleetTabs current="rounds" rights={refs.rights} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        <section className="flex flex-col gap-4">
          <div className="card flex flex-col gap-2 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="flex-1 text-lg font-semibold">
                {r.number} · {r.plate} · {r.driver}
              </h1>
              <Badge tone="neutral">{formatDate(r.date, intl)}</Badge>
            </div>
            <p className={`text-sm ${over ? "text-danger" : "text-muted"}`}>
              {t("fleet.loadOf", {
                kg: r.weight_kg,
                max: r.capacity_kg ?? "—",
                m3: r.volume_m3,
                maxm3: r.capacity_m3 ?? "—",
              })}
            </p>
            {r.start_km != null && (
              <p className="text-sm text-muted">{t("fleet.kmRange", { start: r.start_km, end: r.end_km ?? "…" })}</p>
            )}
            {r.notes && <p className="text-sm">{r.notes}</p>}
          </div>
          {r.stops.length === 0 ? (
            <div className="card">
              <EmptyState title={t("fleet.noStop")} />
            </div>
          ) : (
            <ol className="card divide-y divide-line">
              {r.stops.map((d) => (
                <Stop key={d.id} d={d} signature={refs.require_signature} />
              ))}
            </ol>
          )}
        </section>
        <aside className="flex flex-col gap-4">
          {can("add") && (
            <div className="card p-4">
              <h2 className="mb-2 font-semibold">{t("fleet.addDeliveries")}</h2>
              {pending.length === 0 ? (
                <p className="text-sm text-muted">{t("fleet.noPending")}</p>
              ) : (
                <FleetForm path={`rounds/${r.id}/add`} label={t("fleet.add")}>
                  <Select
                    id="ad-ids"
                    name="delivery_ids"
                    multiple
                    required
                    label={t("fleet.pendingOfDay")}
                    hint={t("fleet.multiHint")}
                    options={pending.map((d) => ({
                      value: d.id,
                      label: `${d.number} · ${d.recipient_name} · ${d.weight_kg} kg`,
                    }))}
                  />
                </FleetForm>
              )}
            </div>
          )}
          {can("remove") && r.stops.length > 0 && (
            <div className="card p-4">
              <FleetForm path={`rounds/${r.id}/remove`} label={t("fleet.remove")}>
                <Select
                  id="rm-id"
                  name="delivery_id"
                  required
                  label={t("fleet.delivery")}
                  placeholder="—"
                  options={r.stops.map((d) => ({ value: d.id, label: `${d.sequence}. ${d.number}` }))}
                />
              </FleetForm>
            </div>
          )}
          {can("start") && (
            <div className="card p-4">
              <FleetForm path={`rounds/${r.id}/start`} label={t("fleet.start")} primary>
                <Field
                  id="st-km"
                  name="start_km"
                  type="number"
                  required
                  min={r.vehicle_odometer}
                  defaultValue={r.vehicle_odometer}
                  label={t("fleet.form.startKm")}
                />
              </FleetForm>
            </div>
          )}
          {can("complete") && (
            <div className="card p-4">
              <FleetForm path={`rounds/${r.id}/complete`} label={t("fleet.complete")} primary>
                <Field
                  id="cp-km"
                  name="end_km"
                  type="number"
                  required
                  min={r.start_km ?? 0}
                  label={t("fleet.form.endKm")}
                />
                <Field id="cp-n" name="notes" label={t("fleet.form.note")} />
              </FleetForm>
            </div>
          )}
          {can("cancel") && (
            <div className="card p-4">
              <FleetForm path={`rounds/${r.id}/cancel`} label={t("fleet.cancelRound")} confirm={t("fleet.confirm")}>
                <Field id="cr-r" name="reason" label={t("fleet.form.reason")} />
              </FleetForm>
            </div>
          )}
        </aside>
      </div>
    </>
  );
}
