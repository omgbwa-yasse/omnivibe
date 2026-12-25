import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { fleetRefs, lastPositions, osmLink, type FleetRefs, type LastPosition } from "@/lib/fleet";
import { formatDateTime } from "@/lib/labels";

import { FleetTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.tabs.positions") };
}

const STALE_MIN = 30;

/** Add-on fleet_gps — last known position of each vehicle (tracker or driver's phone). */
export default async function PositionsPage() {
  const { t, intl } = await getT();
  let refs: FleetRefs;
  let rows: LastPosition[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    [refs, rows] = await Promise.all([fleetRefs(entity.id), lastPositions(entity.id).then((r) => r.data)]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  // eslint-disable-next-line react-hooks/purity -- server component: "now" of this request
  const now = Date.now();
  return (
    <>
      <ControlPanel crumbs={[{ label: t("fleet.title"), href: "/fleet" }, { label: t("fleet.tabs.positions") }]} />
      <FleetTabs current="positions" rights={refs.rights} />
      <div className="flex flex-col gap-3 p-4">
        <p className="text-sm text-muted">{t("fleet.gps.help")}</p>
        <section className="card">
          {rows.length === 0 ? (
            <EmptyState title={t("fleet.gps.none")} />
          ) : (
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr className="border-b border-line">
                  <th className="px-4 py-2">{t("fleet.form.plate")}</th>
                  <th>{t("fleet.gps.at")}</th>
                  <th>{t("fleet.gps.speed")}</th>
                  <th>{t("fleet.gps.where")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((p) => {
                  const minutes = Math.round((now - new Date(p.at).getTime()) / 60000);
                  return (
                    <tr key={p.vehicle_id}>
                      <td className="px-4 py-2 font-medium">
                        <Link href={`/fleet/vehicles/${p.vehicle_id}`} className="text-brand hover:underline">
                          {p.plate}
                        </Link>
                      </td>
                      <td className={minutes > STALE_MIN ? "text-warning-text" : ""}>
                        {formatDateTime(p.at, intl)}
                        {minutes > STALE_MIN && ` · ${t("fleet.gps.stale")}`}
                      </td>
                      <td>{p.speed_kmh !== null ? `${Number(p.speed_kmh)} km/h` : "—"}</td>
                      <td>
                        <a
                          href={osmLink(p.latitude, p.longitude)}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-brand hover:underline"
                        >
                          {Number(p.latitude).toFixed(5)}, {Number(p.longitude).toFixed(5)}
                        </a>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </>
  );
}
