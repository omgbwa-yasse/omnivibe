import type { Metadata } from "next";
import Link from "next/link";

import { Field } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { STATUS_TONE, fleetRefs, myRounds, type FleetRefs, type RoundDetail } from "@/lib/fleet";

import { FleetForm } from "../forms";
import { SharePosition } from "../share-position";
import { Stop } from "../stop";
import { FleetTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.tabs.my") };
}

/** F11 — the driver's day, on the phone: start, deliver each stop, return. */
export default async function MyRoundPage() {
  const { t } = await getT();
  let refs: FleetRefs;
  let list: RoundDetail[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    refs = await fleetRefs(entity.id);
    list = await myRounds(entity.id);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("fleet.title"), href: "/fleet" }, { label: t("fleet.tabs.my") }]} />
      <FleetTabs current="my" rights={refs.rights} />
      <div className="mx-auto flex max-w-2xl flex-col gap-4 p-4">
        <p className="text-sm">
          <Link href="/driver" className="text-brand hover:underline">
            Version hors ligne de ma tournée (sans réseau)
          </Link>
        </p>
        {list.length === 0 && (
          <div className="card">
            <EmptyState title={t("fleet.noRoundToday")} />
          </div>
        )}
        {list.map((r) => {
          const can = (a: string) => r.allowed_actions.includes(a);
          return (
            <section key={r.id} className="card flex flex-col">
              <div className="flex flex-wrap items-center gap-2 border-b border-line p-4">
                <h2 className="flex-1 font-semibold">
                  {r.number} · {r.plate}
                </h2>
                <Badge tone={STATUS_TONE[r.status]}>{t(`fleet.roundStatus.${r.status}`)}</Badge>
              </div>
              {can("start") && (
                <div className="border-b border-line p-4">
                  <FleetForm path={`rounds/${r.id}/start`} label={t("fleet.start")} primary>
                    <Field
                      id={`st-${r.id}`}
                      name="start_km"
                      type="number"
                      inputMode="numeric"
                      required
                      defaultValue={r.vehicle_odometer}
                      label={t("fleet.form.startKm")}
                    />
                  </FleetForm>
                </div>
              )}
              <ol className="divide-y divide-line">
                {r.stops.map((d) => (
                  <Stop key={d.id} d={d} signature={refs.require_signature} />
                ))}
              </ol>
              {can("complete") && (
                <div className="border-t border-line p-4">
                  <FleetForm path={`rounds/${r.id}/complete`} label={t("fleet.complete")} primary>
                    <Field
                      id={`cp-${r.id}`}
                      name="end_km"
                      type="number"
                      inputMode="numeric"
                      required
                      label={t("fleet.form.endKm")}
                    />
                  </FleetForm>
                </div>
              )}
              {r.status === "in_progress" && (
                <div className="border-t border-line p-4">
                  <SharePosition vehicleId={r.vehicle_id} />
                </div>
              )}
              <p className="border-t border-line p-4 text-sm">
                <Link href={`/fleet/vehicles/${r.vehicle_id}`} className="text-brand hover:underline">
                  {t("fleet.vehicleOfDay")}
                </Link>
              </p>
            </section>
          );
        })}
      </div>
    </>
  );
}
