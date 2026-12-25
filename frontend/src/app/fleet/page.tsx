import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { STATUS_TONE, deliveries, fleetRefs, type DeliveryRow, type FleetRefs } from "@/lib/fleet";
import { formatDate } from "@/lib/labels";

import { FleetForm } from "./forms";
import { FleetTabs } from "./tabs";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.title") };
}

type Search = { state?: string; date?: string };
const STATES = ["open", "pending", "delivered", "failed", "all"] as const;

/** F09 — deliveries: open ones by default, filtered by date; dispatchers create them. */
export default async function DeliveriesPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let refs: FleetRefs;
  let rows: DeliveryRow[];
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await fleetRefs(entity.id);
    rows = (await deliveries(entity.id, sp.state ?? "open", sp.date)).data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/fleet?${p}`;
  };
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("fleet.title") }]} />
      <FleetTabs current="deliveries" rights={r} />
      <div className="px-4 pt-4">
        {r.dispatch && (
          <div className="flex flex-wrap items-center gap-3">
            <FleetForm path="deliveries" label={t("fleet.newDelivery")} redirectTo="deliveries" primary>
              <input type="hidden" name="entity_id" value={entityId} />
              <Field id="nd-name" name="recipient_name" required label={t("fleet.form.recipient")} />
              <Field id="nd-phone" name="recipient_phone" label={t("fleet.form.phone")} />
              <Field id="nd-address" name="address" required label={t("fleet.form.address")} />
              <Select
                id="nd-zone"
                name="zone_id"
                label={t("fleet.form.zone")}
                placeholder="—"
                options={refs.zones.filter((z) => z.is_active).map((z) => ({ value: z.id, label: z.label }))}
              />
              <Field
                id="nd-on"
                name="planned_on"
                type="date"
                required
                defaultValue={new Date().toISOString().slice(0, 10)}
                label={t("fleet.form.date")}
              />
              <Field id="nd-window" name="window" label={t("fleet.form.window")} placeholder="8h–12h" />
              <div className="grid grid-cols-3 gap-2">
                <Field
                  id="nd-pk"
                  name="packages"
                  type="number"
                  min={1}
                  defaultValue={1}
                  label={t("fleet.form.packages")}
                />
                <Field id="nd-kg" name="weight_kg" type="number" min={0} step="0.01" label={t("fleet.form.weight")} />
                <Field id="nd-m3" name="volume_m3" type="number" min={0} step="0.001" label={t("fleet.form.volume")} />
              </div>
              <Field id="nd-origin" name="origin" label={t("fleet.form.origin")} />
              <TextArea id="nd-instr" name="instructions" rows={2} label={t("fleet.form.instructions")} />
            </FleetForm>
          </div>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <section className="flex flex-col gap-3">
          <div className="flex flex-wrap items-end gap-2">
            <nav
              aria-label={t("fleet.stateFilter")}
              className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
            >
              {STATES.map((s) => (
                <Link
                  key={s}
                  href={href({ state: s === "open" ? undefined : s })}
                  className={chip((sp.state ?? "open") === s)}
                >
                  {t(`fleet.state.${s}`)}
                </Link>
              ))}
            </nav>
            <form method="get" className="flex items-end gap-2">
              {sp.state && <input type="hidden" name="state" value={sp.state} />}
              <Field id="f-date" name="date" type="date" defaultValue={sp.date} label={t("fleet.form.date")} />
              <ConfirmButton className="btn-secondary h-9 text-sm">{t("fleet.filter")}</ConfirmButton>
            </form>
          </div>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("fleet.noDelivery")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((d) => (
                <li key={d.id} className="flex flex-wrap items-start gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <Link href={`/fleet/deliveries/${d.id}`} className="font-medium text-brand hover:underline">
                      {d.number} · {d.recipient_name}
                    </Link>
                    <p className="text-sm text-muted">
                      {[d.address, d.zone, d.origin, d.round_number].filter(Boolean).join(" · ")}
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    <Badge tone="neutral">{formatDate(d.planned_on, intl)}</Badge>
                    <Badge tone={STATUS_TONE[d.status]}>{t(`fleet.deliveryStatus.${d.status}`)}</Badge>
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
