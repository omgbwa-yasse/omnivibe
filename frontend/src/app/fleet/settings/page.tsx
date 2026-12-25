import type { Metadata } from "next";

import { DialogSlot } from "@/components/dialog-slot";
import { Field } from "@/components/form";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { fleetRefs, fleetReport, type FleetRefs } from "@/lib/fleet";

import { FleetForm } from "../forms";
import { FleetTabs } from "../tabs";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.tabs.settings") };
}

type Search = { start?: string; end?: string };
type Costs = {
  rows: {
    vehicle_id: string;
    plate: string;
    fuel: string;
    expenses: string;
    incidents: string;
    km: number;
    total: string;
    cost_per_km: string | null;
    consumption: string | null;
  }[];
  total: string;
  km: number;
  cost_per_km: string | null;
};
type DeliveriesReport = {
  total: number;
  delivered: number;
  failed: number;
  open: number;
  success_rate: number;
  on_date_rate: number;
};
type Compliance = {
  documents_expired: { plate: string; document: string }[];
  documents_soon: { plate: string; document: string; expires_on: string }[];
  licences: { name: string; expires_on: string }[];
  services_due: { plate: string; label: string }[];
};
type RoundsReport = { completed: number; km: number; deliveries: number; per_round: number; km_per_round: number };

/** R01–R04 and reference lists (vehicle types, document types, zones). */
export default async function FleetSettingsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t } = await getT();
  let refs: FleetRefs;
  let entityId: number;
  let costs: Costs | null = null;
  let dl: DeliveriesReport | null = null;
  let comp: Compliance | null = null;
  let rr: RoundsReport | null = null;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await fleetRefs(entity.id);
    if (refs.rights.report || refs.rights.manage)
      [costs, dl, comp, rr] = await Promise.all([
        fleetReport<Costs>("costs", entity.id, sp.start, sp.end),
        fleetReport<DeliveriesReport>("deliveries", entity.id, sp.start, sp.end),
        fleetReport<Compliance>("compliance", entity.id),
        fleetReport<RoundsReport>("rounds", entity.id, sp.start, sp.end),
      ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const stat = (label: string, value: number | string, warn = false) => (
    <div className="rounded-lg border border-line p-3">
      <p className="text-xs text-muted">{label}</p>
      <p className={`text-xl font-semibold ${warn ? "text-danger" : ""}`}>{value}</p>
    </div>
  );
  const lists = [
    { kind: "vehicle_types", title: t("fleet.lists.vehicleTypes"), rows: refs.vehicle_types },
    { kind: "document_types", title: t("fleet.lists.documentTypes"), rows: refs.document_types },
    { kind: "zones", title: t("fleet.lists.zones"), rows: refs.zones },
  ] as const;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("fleet.title"), href: "/fleet" }, { label: t("fleet.tabs.settings") }]} />
      <FleetTabs current="settings" rights={refs.rights} />
      <div className="flex flex-col gap-4 p-4">
        {costs && dl && comp && rr && (
          <section className="card flex flex-col gap-4 p-4">
            <div className="flex flex-wrap items-end gap-3">
              <h2 className="flex-1 font-semibold">{t("fleet.reports.title")}</h2>
              <form method="get" className="flex flex-wrap items-end gap-2">
                <Field id="rp-s" name="start" type="date" defaultValue={sp.start} label={t("fleet.reports.start")} />
                <Field id="rp-e" name="end" type="date" defaultValue={sp.end} label={t("fleet.reports.end")} />
                <ConfirmButton className="btn-secondary h-9 text-sm">{t("fleet.filter")}</ConfirmButton>
              </form>
            </div>
            <h3 className="text-sm font-medium">{t("fleet.reports.deliveries")}</h3>
            <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-6">
              {stat(t("fleet.reports.total"), dl.total)}
              {stat(t("fleet.reports.delivered"), dl.delivered)}
              {stat(t("fleet.reports.failed"), dl.failed, dl.failed > 0)}
              {stat(t("fleet.reports.open"), dl.open)}
              {stat(t("fleet.reports.success"), `${dl.success_rate} %`)}
              {stat(t("fleet.reports.onDate"), `${dl.on_date_rate} %`)}
            </div>
            <h3 className="text-sm font-medium">{t("fleet.reports.rounds")}</h3>
            <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-5">
              {stat(t("fleet.reports.completed"), rr.completed)}
              {stat(t("fleet.reports.km"), rr.km)}
              {stat(t("fleet.reports.perRound"), rr.per_round)}
              {stat(t("fleet.reports.kmPerRound"), rr.km_per_round)}
            </div>
            <h3 className="text-sm font-medium">{t("fleet.reports.costs")}</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-left text-muted">
                  <tr>
                    <th className="py-1">{t("fleet.form.plate")}</th>
                    <th>{t("fleet.fuel")}</th>
                    <th>{t("fleet.reports.expenses")}</th>
                    <th>{t("fleet.reports.incidents")}</th>
                    <th>km</th>
                    <th>{t("fleet.reports.total")}</th>
                    <th>{t("fleet.reports.perKm")}</th>
                    <th>L/100</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {costs.rows.map((c) => (
                    <tr key={c.vehicle_id}>
                      <td className="py-1 font-medium">{c.plate}</td>
                      <td>{c.fuel}</td>
                      <td>{c.expenses}</td>
                      <td>{c.incidents}</td>
                      <td>{c.km}</td>
                      <td>{c.total}</td>
                      <td>{c.cost_per_km ?? "—"}</td>
                      <td>{c.consumption ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <h3 className="text-sm font-medium">{t("fleet.reports.compliance")}</h3>
            <ul className="text-sm">
              {comp.documents_expired.map((x, i) => (
                <li key={`e${i}`} className="text-danger">
                  {x.plate} · {x.document}
                </li>
              ))}
              {comp.documents_soon.map((x, i) => (
                <li key={`s${i}`}>
                  {x.plate} · {x.document} · {x.expires_on}
                </li>
              ))}
              {comp.licences.map((x, i) => (
                <li key={`l${i}`}>{t("fleet.reports.licence", { name: x.name, date: x.expires_on })}</li>
              ))}
              {comp.services_due.map((x, i) => (
                <li key={`v${i}`} className="text-warning-text">
                  {x.plate} · {x.label}
                </li>
              ))}
              {!comp.documents_expired.length &&
                !comp.documents_soon.length &&
                !comp.licences.length &&
                !comp.services_due.length && <li className="text-muted">{t("fleet.reports.allGood")}</li>}
            </ul>
          </section>
        )}

        {lists.map((list) => (
          <section key={list.kind} className="card flex flex-col gap-2 p-4">
            <h2 className="font-semibold">{list.title}</h2>
            <ul className="divide-y divide-line">
              {list.rows.map((x) => (
                <li key={x.id} className="py-2">
                  {refs.rights.manage ? (
                    <DialogSlot label={t("fleet.edit")} icon={false} tone="secondary">
                      <FleetForm
                        path={`references/${list.kind}`}
                        label={t("fleet.save")}
                        inline
                        bools={["is_active", ...(list.kind === "document_types" ? ["mandatory"] : [])]}
                      >
                        <input type="hidden" name="entity_id" value={entityId} />
                        <input type="hidden" name="code" value={x.code} />
                        <code className="w-28 text-xs text-muted">{x.code}</code>
                        <input
                          name="labels.fr"
                          defaultValue={x.labels.fr}
                          aria-label={t("fleet.lists.labelFr")}
                          className="input h-9 w-48"
                        />
                        <input
                          name="labels.en"
                          defaultValue={x.labels.en}
                          aria-label={t("fleet.lists.labelEn")}
                          className="input h-9 w-48"
                        />
                        {"licence_category" in x && (
                          <>
                            <input
                              name="licence_category"
                              defaultValue={x.licence_category}
                              aria-label={t("fleet.lists.licence")}
                              className="input h-9 w-16"
                            />
                            <input
                              name="capacity_kg"
                              type="number"
                              defaultValue={x.capacity_kg ?? undefined}
                              aria-label={t("fleet.form.capacityKg")}
                              className="input h-9 w-24"
                            />
                          </>
                        )}
                        {"fee_per_kg" in x && (
                          <>
                            <input
                              name="fee"
                              type="number"
                              min="0"
                              defaultValue={x.fee ?? undefined}
                              aria-label={t("fleet.billing.zoneFee")}
                              placeholder={t("fleet.billing.zoneFee")}
                              className="input h-9 w-28"
                            />
                            <input
                              name="fee_per_kg"
                              type="number"
                              min="0"
                              step="0.01"
                              defaultValue={x.fee_per_kg ?? undefined}
                              aria-label={t("fleet.billing.perKg")}
                              placeholder={t("fleet.billing.perKg")}
                              className="input h-9 w-24"
                            />
                          </>
                        )}
                        {"mandatory" in x && (
                          <label className="flex items-center gap-1 text-sm">
                            <input type="checkbox" name="mandatory" defaultChecked={x.mandatory} />
                            {t("fleet.lists.mandatory")}
                          </label>
                        )}
                        <label className="flex items-center gap-1 text-sm">
                          <input type="checkbox" name="is_active" defaultChecked={x.is_active} />
                          {t("fleet.active")}
                        </label>
                      </FleetForm>
                    </DialogSlot>
                  ) : (
                    <span className="text-sm">{x.label}</span>
                  )}
                </li>
              ))}
            </ul>
            {refs.rights.manage && (
              <FleetForm path={`references/${list.kind}`} label={t("fleet.create")} inline bools={["is_active"]}>
                <input type="hidden" name="entity_id" value={entityId} />
                <input type="hidden" name="is_active" value="true" />
                <input
                  name="code"
                  aria-label={t("fleet.lists.code")}
                  placeholder={t("fleet.lists.code")}
                  className="input h-9 w-28"
                />
                <input
                  name="labels.fr"
                  aria-label={t("fleet.lists.labelFr")}
                  placeholder={t("fleet.lists.labelFr")}
                  className="input h-9 w-48"
                />
                <input
                  name="labels.en"
                  aria-label={t("fleet.lists.labelEn")}
                  placeholder={t("fleet.lists.labelEn")}
                  className="input h-9 w-48"
                />
              </FleetForm>
            )}
          </section>
        ))}
      </div>
    </>
  );
}
