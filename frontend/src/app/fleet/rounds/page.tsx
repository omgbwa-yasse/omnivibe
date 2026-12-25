import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { STATUS_TONE, fleetRefs, rounds, vehicles, type FleetRefs, type RoundRow, type VehicleRow } from "@/lib/fleet";
import { formatDate } from "@/lib/labels";

import { FleetForm } from "../forms";
import { FleetTabs } from "../tabs";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.tabs.rounds") };
}

type Search = { date?: string };

/** F10 — rounds: open ones (or a day); dispatchers create a round, then add its deliveries. */
export default async function RoundsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let refs: FleetRefs;
  let rows: RoundRow[];
  let vans: VehicleRow[] = [];
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await fleetRefs(entity.id);
    rows = (await rounds(entity.id, sp.date)).data;
    if (refs.rights.dispatch) vans = (await vehicles(entity.id, "available")).data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("fleet.title"), href: "/fleet" }, { label: t("fleet.tabs.rounds") }]} />
      <FleetTabs current="rounds" rights={r} />
      <div className="px-4 pt-4">
        {r.dispatch && (
          <div className="flex flex-wrap items-center gap-3">
            <FleetForm path="rounds" label={t("fleet.newRound")} redirectTo="rounds" primary>
              <input type="hidden" name="entity_id" value={entityId} />
              <Field
                id="nr-date"
                name="date"
                type="date"
                required
                defaultValue={new Date().toISOString().slice(0, 10)}
                label={t("fleet.form.date")}
              />
              <Select
                picker
                id="nr-v"
                name="vehicle_id"
                required
                label={t("fleet.form.vehicle")}
                placeholder="—"
                options={vans.map((v) => ({
                  value: v.id,
                  label: `${v.plate} · ${v.type_label}${v.document_problems.length ? " ⚠" : ""}`,
                }))}
              />
              <Select
                picker
                id="nr-d"
                name="driver_id"
                required
                label={t("fleet.form.driver")}
                placeholder="—"
                options={refs.drivers
                  .filter((d) => d.is_active)
                  .map((d) => ({ value: d.id, label: `${d.name} (${d.licence_categories.join(", ") || "—"})` }))}
              />
              <Field id="nr-notes" name="notes" label={t("fleet.form.note")} />
            </FleetForm>
          </div>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <section className="flex flex-col gap-3">
          <form method="get" className="flex items-end gap-2">
            <Field id="r-date" name="date" type="date" defaultValue={sp.date} label={t("fleet.form.date")} />
            <ConfirmButton className="btn-secondary h-9 text-sm">{t("fleet.filter")}</ConfirmButton>
          </form>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("fleet.noRound")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((x) => (
                <li key={x.id} className="flex flex-wrap items-start gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <Link href={`/fleet/rounds/${x.id}`} className="font-medium text-brand hover:underline">
                      {x.number} · {x.plate}
                    </Link>
                    <p className="text-sm text-muted">
                      {x.driver} · {t("fleet.progress", { done: x.delivered + x.failed, total: x.deliveries })}
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    <Badge tone="neutral">{formatDate(x.date, intl)}</Badge>
                    <Badge tone={STATUS_TONE[x.status]}>{t(`fleet.roundStatus.${x.status}`)}</Badge>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
