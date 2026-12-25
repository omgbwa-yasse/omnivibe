import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  EXPENSES,
  INCIDENTS,
  LIABILITIES,
  SEVERITIES,
  STATUS_TONE,
  fleetRefs,
  vehicle,
  type FleetRefs,
  type VehicleDetail,
} from "@/lib/fleet";
import { formatDate, formatDateTime } from "@/lib/labels";

import { FleetForm } from "../../forms";
import { FleetTabs } from "../../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.vehicle") };
}

/** F02, F04–F08 — one vehicle: documents, maintenance, fuel, expenses, incidents. */
export default async function VehiclePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let v: VehicleDetail;
  let refs: FleetRefs;
  try {
    v = await vehicle(id);
    refs = await fleetRefs(v.entity_id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (a: string) => v.allowed_actions.includes(a);
  const manage = refs.rights.manage;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("fleet.title"), href: "/fleet" },
          { label: t("fleet.tabs.vehicles"), href: "/fleet/vehicles" },
          { label: v.plate },
        ]}
      />
      <FleetTabs current={manage || refs.rights.view ? "vehicles" : "my"} rights={refs.rights} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        <section className="flex flex-col gap-4">
          <div className="card flex flex-col gap-2 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="flex-1 text-lg font-semibold">
                {v.plate} · {v.type_label}
              </h1>
              <Badge tone={STATUS_TONE[v.status]}>{t(`fleet.vehicleStatus.${v.status}`)}</Badge>
            </div>
            <p className="text-sm text-muted">
              {[`${v.make} ${v.model}`.trim(), v.year, v.vin, t(`fleet.energy.${v.energy}`), v.unit_name]
                .filter(Boolean)
                .join(" · ")}
            </p>
            <p className="text-sm">
              {v.odometer.toLocaleString(intl)} km ·{" "}
              {t("fleet.capacity", { kg: v.effective_capacity_kg ?? "—", m3: v.effective_capacity_m3 ?? "—" })}
              {v.reference_consumption && ` · ${v.reference_consumption} L/100 km`}
            </p>
            {v.status_reason && <p className="text-sm text-warning-text">{v.status_reason}</p>}
            {v.document_problems.length > 0 && (
              <p className="text-sm text-danger">{t("fleet.missingDocs", { list: v.document_problems.join(", ") })}</p>
            )}
          </div>

          <div className="card flex flex-col gap-2 p-4">
            <h2 className="font-semibold">{t("fleet.documents")}</h2>
            <ul className="divide-y divide-line text-sm">
              {v.documents.map((d) => (
                <li key={d.id} className="flex flex-wrap gap-2 py-2">
                  <span className="flex-1">
                    {d.type} {d.reference && <span className="text-muted">· {d.reference}</span>}
                  </span>
                  {d.expires_on && (
                    <Badge tone={d.expired ? "danger" : "neutral"}>
                      {t("fleet.until", { date: formatDate(d.expires_on, intl) })}
                    </Badge>
                  )}
                </li>
              ))}
            </ul>
          </div>

          <div className="card flex flex-col gap-2 p-4">
            <h2 className="font-semibold">{t("fleet.services")}</h2>
            {v.services.length === 0 && <p className="text-sm text-muted">—</p>}
            <ul className="divide-y divide-line text-sm">
              {v.services.map((s) => (
                <li key={s.id} className="flex flex-col gap-2 py-2">
                  <div className="flex flex-wrap gap-2">
                    <span className="flex-1 font-medium">{s.label}</span>
                    {s.next_due_km != null && <Badge tone={s.due ? "warning" : "neutral"}>{s.next_due_km} km</Badge>}
                    {s.next_due_on && (
                      <Badge tone={s.due ? "warning" : "neutral"}>{formatDate(s.next_due_on, intl)}</Badge>
                    )}
                  </div>
                  {can("service") && (
                    <FleetForm path={`vehicles/${v.id}/service-done`} label={t("fleet.serviceDone")} inline>
                      <input type="hidden" name="service_id" value={s.id} />
                      <input name="km" type="number" aria-label="km" placeholder="km" className="input h-9 w-28" />
                      <input
                        name="cost"
                        type="number"
                        aria-label={t("fleet.form.cost")}
                        placeholder={t("fleet.form.cost")}
                        className="input h-9 w-28"
                      />
                    </FleetForm>
                  )}
                </li>
              ))}
            </ul>
          </div>

          <div className="card flex flex-col gap-2 p-4">
            <h2 className="font-semibold">{t("fleet.fuel")}</h2>
            <ul className="divide-y divide-line text-sm">
              {v.fuel.map((f) => (
                <li key={f.id} className="flex flex-wrap gap-2 py-2">
                  <span className="flex-1">
                    {formatDate(f.on, intl)} · {f.litres} L · {f.amount} · {f.odometer} km
                  </span>
                  {f.consumption && <Badge tone={f.anomaly ? "danger" : "neutral"}>{f.consumption} L/100 km</Badge>}
                </li>
              ))}
            </ul>
          </div>

          <div className="card flex flex-col gap-2 p-4">
            <h2 className="font-semibold">{t("fleet.incidentsAndExpenses")}</h2>
            <ul className="divide-y divide-line text-sm">
              {v.incidents.map((i) => (
                <li key={i.id} className="flex flex-col gap-1 py-2">
                  <div className="flex flex-wrap gap-2">
                    <span className="flex-1 font-medium">
                      {t(`fleet.incident.${i.kind}`)} · {formatDateTime(i.at, intl)}
                    </span>
                    <Badge tone={i.status === "open" ? "warning" : "neutral"}>
                      {t(`fleet.severity.${i.severity}`)}
                    </Badge>
                  </div>
                  <p>{i.description}</p>
                  {manage && i.status === "open" && (
                    <FleetForm path={`incidents/${i.id}/close`} label={t("fleet.closeIncident")} inline>
                      <input
                        name="note"
                        aria-label={t("fleet.form.note")}
                        placeholder={t("fleet.form.note")}
                        className="input h-9 min-w-48 flex-1"
                      />
                    </FleetForm>
                  )}
                </li>
              ))}
              {v.expenses.map((e) => (
                <li key={e.id} className="py-2">
                  {formatDate(e.on, intl)} · {t(`fleet.expense.${e.kind}`)} · {e.amount} {e.label}
                </li>
              ))}
            </ul>
          </div>
        </section>

        <aside className="flex flex-col gap-4">
          {can("fuel") && (
            <div>
              <div className="mt-3">
                <FleetForm path={`vehicles/${v.id}/fuel`} label={t("fleet.addFuel")} bools={["full_tank"]}>
                  <Field id="fu-l" name="litres" type="number" step="0.01" required label={t("fleet.form.litres")} />
                  <Field id="fu-a" name="amount" type="number" step="0.01" required label={t("fleet.form.amount")} />
                  <Field
                    id="fu-k"
                    name="odometer"
                    type="number"
                    required
                    min={v.odometer}
                    label={t("fleet.form.odometer")}
                  />
                  <Field id="fu-s" name="station" label={t("fleet.form.station")} />
                  <label className="flex items-center gap-2 text-sm">
                    <input type="checkbox" name="full_tank" defaultChecked />
                    {t("fleet.form.fullTank")}
                  </label>
                </FleetForm>
              </div>
            </div>
          )}
          {can("incident") && (
            <div>
              <div className="mt-3">
                <FleetForm
                  path={`vehicles/${v.id}/incident`}
                  label={t("fleet.reportIncident")}
                  bools={["make_unavailable"]}
                >
                  <Select
                    id="in-k"
                    name="kind"
                    required
                    label={t("fleet.form.kind")}
                    placeholder="—"
                    options={INCIDENTS.map((k) => ({ value: k, label: t(`fleet.incident.${k}`) }))}
                  />
                  <Select
                    id="in-s"
                    name="severity"
                    label={t("fleet.form.severity")}
                    options={SEVERITIES.map((k) => ({ value: k, label: t(`fleet.severity.${k}`) }))}
                  />
                  <Select
                    id="in-l"
                    name="liability"
                    label={t("fleet.form.liability")}
                    options={LIABILITIES.map((k) => ({ value: k, label: t(`fleet.liability.${k}`) }))}
                  />
                  <TextArea id="in-d" name="description" required rows={3} label={t("fleet.form.description")} />
                  <Field id="in-c" name="cost" type="number" label={t("fleet.form.cost")} />
                  {manage && (
                    <label className="flex items-center gap-2 text-sm">
                      <input type="checkbox" name="make_unavailable" />
                      {t("fleet.form.makeUnavailable")}
                    </label>
                  )}
                </FleetForm>
              </div>
            </div>
          )}
          {can("expense") && (
            <div>
              <div className="mt-3">
                <FleetForm path={`vehicles/${v.id}/expense`} label={t("fleet.addExpense")}>
                  <Select
                    id="ex-k"
                    name="kind"
                    required
                    label={t("fleet.form.kind")}
                    placeholder="—"
                    options={EXPENSES.map((k) => ({ value: k, label: t(`fleet.expense.${k}`) }))}
                  />
                  <Field id="ex-a" name="amount" type="number" step="0.01" required label={t("fleet.form.amount")} />
                  <Field id="ex-l" name="label" label={t("fleet.form.label")} />
                </FleetForm>
              </div>
            </div>
          )}
          {can("document") && (
            <div>
              <div className="mt-3">
                <FleetForm path={`vehicles/${v.id}/document`} label={t("fleet.addDocument")}>
                  <Select
                    id="dc-t"
                    name="type_id"
                    required
                    label={t("fleet.form.documentType")}
                    placeholder="—"
                    options={refs.document_types
                      .filter((d) => d.is_active)
                      .map((d) => ({ value: d.id, label: d.label }))}
                  />
                  <Field id="dc-r" name="reference" label={t("fleet.form.reference")} />
                  <Field id="dc-i" name="issuer" label={t("fleet.form.issuer")} />
                  <Field id="dc-from" name="issued_on" type="date" label={t("fleet.form.issuedOn")} />
                  <Field id="dc-to" name="expires_on" type="date" label={t("fleet.form.expiresOn")} />
                  <Field id="dc-c" name="cost" type="number" label={t("fleet.form.cost")} />
                </FleetForm>
              </div>
            </div>
          )}
          {can("service") && (
            <div>
              <div className="mt-3">
                <FleetForm path={`vehicles/${v.id}/service`} label={t("fleet.addService")}>
                  <Field
                    id="sv-l"
                    name="label"
                    required
                    label={t("fleet.form.label")}
                    placeholder={t("fleet.form.serviceExample")}
                  />
                  <Field id="sv-km" name="interval_km" type="number" label={t("fleet.form.intervalKm")} />
                  <Field id="sv-m" name="interval_months" type="number" label={t("fleet.form.intervalMonths")} />
                  <Field id="sv-d" name="last_done_on" type="date" label={t("fleet.form.lastDoneOn")} />
                  <Field id="sv-k" name="last_done_km" type="number" label={t("fleet.form.lastDoneKm")} />
                </FleetForm>
              </div>
            </div>
          )}
          {can("reading") && manage && (
            <div className="card p-4">
              <FleetForm path={`vehicles/${v.id}/reading`} label={t("fleet.save")} inline>
                <input
                  name="km"
                  type="number"
                  min={v.odometer}
                  aria-label={t("fleet.form.odometer")}
                  placeholder={t("fleet.form.odometer")}
                  className="input h-9 w-36"
                />
              </FleetForm>
            </div>
          )}
          {(can("unavailable") || can("available")) && (
            <div className="card p-4">
              {can("unavailable") ? (
                <FleetForm path={`vehicles/${v.id}/unavailable`} label={t("fleet.makeUnavailable")} inline>
                  <input
                    name="reason"
                    aria-label={t("fleet.form.reason")}
                    placeholder={t("fleet.form.reason")}
                    className="input h-9 min-w-48 flex-1"
                  />
                </FleetForm>
              ) : (
                <FleetForm path={`vehicles/${v.id}/available`} label={t("fleet.makeAvailable")} inline />
              )}
            </div>
          )}
          {can("update") && (
            <div>
              <FleetForm path={`vehicles/${v.id}`} method="PATCH" label={t("fleet.edit")}>
                <Field id="ev-p" name="plate" defaultValue={v.plate} label={t("fleet.form.plate")} />
                <Field id="ev-mk" name="make" defaultValue={v.make} label={t("fleet.form.make")} />
                <Field id="ev-md" name="model" defaultValue={v.model} label={t("fleet.form.model")} />
                <Field
                  id="ev-y"
                  name="year"
                  type="number"
                  defaultValue={v.year ?? undefined}
                  label={t("fleet.form.year")}
                />
                <Field id="ev-vin" name="vin" defaultValue={v.vin} label="VIN" />
                <Field
                  id="ev-kg"
                  name="capacity_kg"
                  type="number"
                  defaultValue={v.capacity_kg ?? undefined}
                  label={t("fleet.form.capacityKg")}
                />
                <Field
                  id="ev-m3"
                  name="capacity_m3"
                  type="number"
                  step="0.01"
                  defaultValue={v.capacity_m3 ?? undefined}
                  label={t("fleet.form.capacityM3")}
                />
                <Field
                  id="ev-c"
                  name="reference_consumption"
                  type="number"
                  step="0.1"
                  defaultValue={v.reference_consumption ?? undefined}
                  label={t("fleet.form.referenceConsumption")}
                />
                <Select
                  picker
                  id="ev-dd"
                  name="default_driver_id"
                  defaultValue={v.default_driver_id ?? ""}
                  label={t("fleet.form.driver")}
                  placeholder="—"
                  options={refs.drivers.map((d) => ({ value: d.id, label: d.name }))}
                />
              </FleetForm>
            </div>
          )}
          {can("retire") && (
            <div className="card p-4">
              <FleetForm path={`vehicles/${v.id}/retire`} label={t("fleet.retire")} inline confirm={t("fleet.confirm")}>
                <input
                  name="reason"
                  aria-label={t("fleet.form.reason")}
                  placeholder={t("fleet.form.reason")}
                  className="input h-9 min-w-48 flex-1"
                />
              </FleetForm>
            </div>
          )}
        </aside>
      </div>
    </>
  );
}
