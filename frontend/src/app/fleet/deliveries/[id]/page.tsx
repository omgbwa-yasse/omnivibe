import type { Metadata } from "next";

import { Field } from "@/components/form";
import { ApiErrorState, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { delivery, fleetRefs, type DeliveryDetail, type FleetRefs } from "@/lib/fleet";
import { formatDate, formatDateTime } from "@/lib/labels";

import { FleetForm } from "../../forms";
import { Stop } from "../../stop";
import { FleetTabs } from "../../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.delivery") };
}

/** F09, F11, F12 — one delivery: details, proof or failure, journal, tracking link. */
export default async function DeliveryPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let d: DeliveryDetail;
  let refs: FleetRefs;
  try {
    d = await delivery(id);
    refs = await fleetRefs(d.entity_id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (a: string) => d.allowed_actions.includes(a);
  return (
    <>
      <ControlPanel crumbs={[{ label: t("fleet.title"), href: "/fleet" }, { label: d.number }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(d.status)}
          steps={flowSteps("delivery", String(d.status), (v) => t(`fleet.deliveryStatus.${v}`))}
        />
      </div>
      <FleetTabs current="deliveries" rights={refs.rights} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        <section className="flex flex-col gap-4">
          <div className="card flex flex-col gap-3 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="flex-1 text-lg font-semibold">
                {d.number} · {d.recipient_name}
              </h1>
            </div>
            <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-muted">{t("fleet.form.address")}</dt>
                <dd>{d.address || "—"}</dd>
              </div>
              <div>
                <dt className="text-muted">{t("fleet.form.date")}</dt>
                <dd>
                  {formatDate(d.planned_on, intl)} {d.window}
                </dd>
              </div>
              <div>
                <dt className="text-muted">{t("fleet.load")}</dt>
                <dd>
                  {t("fleet.packages", { count: d.packages })} · {d.weight_kg} kg · {d.volume_m3} m³
                </dd>
              </div>
              <div>
                <dt className="text-muted">{t("fleet.round")}</dt>
                <dd>{d.round_number ?? "—"}</dd>
              </div>
              {d.origin && (
                <div>
                  <dt className="text-muted">{t("fleet.form.origin")}</dt>
                  <dd>{d.origin}</dd>
                </div>
              )}
              <div>
                <dt className="text-muted">{t("fleet.attempts")}</dt>
                <dd>
                  {d.attempts} / {refs.max_attempts}
                </dd>
              </div>
              {d.tracking_code && refs.tracking && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("fleet.trackingCode")}</dt>
                  <dd className="font-mono">{d.tracking_code}</dd>
                </div>
              )}
              {d.delivered_at && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("fleet.proof")}</dt>
                  <dd>
                    {formatDateTime(d.delivered_at, intl)} · {d.received_by}
                    <span className="block font-mono text-xs break-all text-muted">{d.proof_hash}</span>
                  </dd>
                </div>
              )}
            </dl>
            {d.signature_image && (
              // eslint-disable-next-line @next/next/no-img-element -- data URL, no optimisation possible
              <img
                src={d.signature_image}
                alt={t("fleet.form.signature")}
                className="h-24 w-fit rounded border border-line bg-white"
              />
            )}
          </div>
          {(can("deliver") || can("fail")) && (
            <ul className="card">
              <Stop d={d} signature={refs.require_signature} />
            </ul>
          )}
          <div className="card flex flex-col gap-2 p-4">
            <h2 className="font-semibold">{t("fleet.journal")}</h2>
            {d.events.length === 0 && <p className="text-sm text-muted">{t("common.nothingYet")}</p>}
            <ul className="flex flex-col gap-1 text-sm">
              {d.events.map((e, i) => (
                <li key={i}>
                  <span className="text-muted">
                    {formatDateTime(e.at, intl)} · {e.actor ?? "—"} —{" "}
                  </span>
                  {e.text}
                </li>
              ))}
            </ul>
            {can("note") && (
              <FleetForm path={`deliveries/${d.id}/notes`} label={t("fleet.addNote")} inline>
                <input
                  name="text"
                  aria-label={t("fleet.form.note")}
                  placeholder={t("fleet.form.note")}
                  className="input h-9 min-w-64 flex-1"
                />
              </FleetForm>
            )}
          </div>
        </section>
        <aside className="flex flex-col gap-4">
          {can("update") && (
            <div className="card p-4">
              <h2 className="mb-2 font-semibold">{t("fleet.edit")}</h2>
              <FleetForm path={`deliveries/${d.id}`} method="PATCH" label={t("fleet.save")}>
                <Field
                  id="ed-name"
                  name="recipient_name"
                  defaultValue={d.recipient_name}
                  label={t("fleet.form.recipient")}
                />
                <Field
                  id="ed-phone"
                  name="recipient_phone"
                  defaultValue={d.recipient_phone}
                  label={t("fleet.form.phone")}
                />
                <Field id="ed-addr" name="address" defaultValue={d.address} label={t("fleet.form.address")} />
                <Field
                  id="ed-on"
                  name="planned_on"
                  type="date"
                  defaultValue={d.planned_on}
                  label={t("fleet.form.date")}
                />
                <Field id="ed-win" name="window" defaultValue={d.window} label={t("fleet.form.window")} />
                <Field
                  id="ed-kg"
                  name="weight_kg"
                  type="number"
                  step="0.01"
                  defaultValue={d.weight_kg}
                  label={t("fleet.form.weight")}
                />
                <Field
                  id="ed-ins"
                  name="instructions"
                  defaultValue={d.instructions}
                  label={t("fleet.form.instructions")}
                />
              </FleetForm>
            </div>
          )}
          {can("reschedule") && (
            <div className="card p-4">
              <FleetForm path={`deliveries/${d.id}/reschedule`} label={t("fleet.reschedule")} primary>
                <Field id="rs-on" name="planned_on" type="date" required label={t("fleet.form.date")} />
              </FleetForm>
            </div>
          )}
          {can("cancel") && (
            <div className="card p-4">
              <FleetForm path={`deliveries/${d.id}/cancel`} label={t("fleet.cancel")} confirm={t("fleet.confirm")}>
                <Field id="cn-r" name="reason" required label={t("fleet.form.reason")} />
              </FleetForm>
            </div>
          )}
        </aside>
      </div>
    </>
  );
}
