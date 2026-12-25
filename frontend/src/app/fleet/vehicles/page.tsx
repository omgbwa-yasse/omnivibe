import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Unit, allRows, entityMembers, type Member, type UnitRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { ENERGIES, STATUS_TONE, fleetRefs, vehicles, type FleetRefs, type VehicleRow } from "@/lib/fleet";
import { formatDate } from "@/lib/labels";

import { FleetForm } from "../forms";
import { FleetTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.tabs.vehicles") };
}

type Search = { status?: string };

/** F02–F03 — the fleet: vehicles (with their compliance) and drivers (with their licence). */
export default async function VehiclesPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let refs: FleetRefs;
  let rows: VehicleRow[];
  let units: UnitRow[] = [];
  let members: Member[] = [];
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await fleetRefs(entity.id);
    rows = (await vehicles(entity.id, sp.status)).data;
    if (refs.rights.manage)
      [units, members] = await Promise.all([
        allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")).catch(() => []),
        entityMembers(entity.id).catch(() => []),
      ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("fleet.title"), href: "/fleet" }, { label: t("fleet.tabs.vehicles") }]} />
      <FleetTabs current="vehicles" rights={r} />
      <div className="flex justify-end px-4 pt-3">
        <AddonLink addon="fleet_maintenance" href="/fleet/maintenance" label="Entretiens en maintenance" />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        <section className="flex flex-col gap-4">
          <nav
            aria-label={t("fleet.stateFilter")}
            className="flex w-fit gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {([undefined, "available", "unavailable", "retired"] as const).map((s) => (
              <Link
                key={s ?? "all"}
                href={s ? `/fleet/vehicles?status=${s}` : "/fleet/vehicles"}
                className={chip(sp.status === s)}
              >
                {t(`fleet.vehicleStatus.${s ?? "all"}`)}
              </Link>
            ))}
          </nav>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("fleet.noVehicle")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((v) => (
                <li key={v.id} className="flex flex-wrap items-start gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <Link href={`/fleet/vehicles/${v.id}`} className="font-medium text-brand hover:underline">
                      {v.plate}
                    </Link>
                    <p className="text-sm text-muted">
                      {[v.type_label, `${v.make} ${v.model}`.trim(), v.unit_name, v.default_driver]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                    {v.document_problems.length > 0 && (
                      <p className="text-sm text-danger">
                        {t("fleet.missingDocs", { list: v.document_problems.join(", ") })}
                      </p>
                    )}
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    <Badge tone="neutral">{v.odometer.toLocaleString(intl)} km</Badge>
                    <Badge tone={STATUS_TONE[v.status]}>{t(`fleet.vehicleStatus.${v.status}`)}</Badge>
                  </div>
                </li>
              ))}
            </ul>
          )}

          <div className="card flex flex-col gap-2 p-4">
            <h2 className="font-semibold">{t("fleet.drivers")}</h2>
            {refs.drivers.length === 0 ? (
              <p className="text-sm text-muted">{t("fleet.noDriver")}</p>
            ) : (
              <ul className="divide-y divide-line text-sm">
                {refs.drivers.map((d) => (
                  <li key={d.id} className="flex flex-wrap gap-2 py-2">
                    <span className="flex-1 font-medium">{d.name}</span>
                    <span className="text-muted">{d.licence_categories.join(", ") || "—"}</span>
                    {d.licence_expires_on && (
                      <Badge tone={d.licence_expired ? "danger" : "neutral"}>
                        {t("fleet.licenceUntil", { date: formatDate(d.licence_expires_on, intl) })}
                      </Badge>
                    )}
                    {!d.is_active && <Badge tone="neutral">{t("fleet.inactive")}</Badge>}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
        {r.manage && (
          <aside className="flex flex-col gap-4">
            <div className="card flex flex-col gap-3 p-4">
              <h2 className="font-semibold">{t("fleet.newVehicle")}</h2>
              <FleetForm path="vehicles" label={t("fleet.create")} redirectTo="vehicles" primary>
                <input type="hidden" name="entity_id" value={entityId} />
                <Field id="nv-plate" name="plate" required label={t("fleet.form.plate")} />
                <Select
                  id="nv-type"
                  name="type_id"
                  required
                  label={t("fleet.form.type")}
                  placeholder="—"
                  options={refs.vehicle_types
                    .filter((x) => x.is_active)
                    .map((x) => ({ value: x.id, label: `${x.label} (${x.licence_category || "—"})` }))}
                />
                <div className="grid grid-cols-2 gap-2">
                  <Field id="nv-make" name="make" label={t("fleet.form.make")} />
                  <Field id="nv-model" name="model" label={t("fleet.form.model")} />
                </div>
                <Select
                  id="nv-energy"
                  name="energy"
                  defaultValue="diesel"
                  label={t("fleet.form.energy")}
                  options={ENERGIES.map((e) => ({ value: e, label: t(`fleet.energy.${e}`) }))}
                />
                <Field id="nv-km" name="odometer" type="number" min={0} label={t("fleet.form.odometer")} />
                <Select
                  id="nv-unit"
                  name="unit_id"
                  label={t("fleet.form.unit")}
                  placeholder="—"
                  options={units.map((u) => ({ value: u.id, label: u.name }))}
                />
              </FleetForm>
            </div>
            <div className="card flex flex-col gap-3 p-4">
              <h2 className="font-semibold">{t("fleet.driverForm")}</h2>
              <FleetForm path="drivers" label={t("fleet.save")} bools={["is_active"]}>
                <input type="hidden" name="entity_id" value={entityId} />
                <Select
                  picker
                  id="dr-user"
                  name="user_id"
                  required
                  label={t("fleet.form.member")}
                  placeholder="—"
                  options={members.map((m) => ({ value: m.id, label: m.name }))}
                />
                <Field id="dr-num" name="licence_number" label={t("fleet.form.licenceNumber")} />
                <Field
                  id="dr-cat"
                  name="licence_categories"
                  label={t("fleet.form.licenceCategories")}
                  placeholder="B, C"
                />
                <Field id="dr-exp" name="licence_expires_on" type="date" label={t("fleet.form.licenceExpires")} />
                <Field id="dr-phone" name="phone" label={t("fleet.form.phone")} />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="is_active" defaultChecked />
                  {t("fleet.active")}
                </label>
              </FleetForm>
            </div>
          </aside>
        )}
      </div>
    </>
  );
}
