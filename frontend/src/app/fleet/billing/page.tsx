import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { billingPending, fleetRefs, type BillingPending, type FleetRefs } from "@/lib/fleet";
import { formatDateTime } from "@/lib/labels";

import { FleetForm } from "../forms";
import { FleetTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fleet.tabs.billing") };
}

/** Add-on fleet_billing — delivered, not yet invoiced deliveries with a fee; one invoice per customer. */
export default async function BillingPage() {
  const { t, intl } = await getT();
  let refs: FleetRefs;
  let pending: BillingPending;
  let entityId = 0;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [refs, pending] = await Promise.all([fleetRefs(entity.id), billingPending(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const customers = new Map<number, { name: string; total: number; count: number }>();
  for (const d of pending.data) {
    const c = customers.get(d.contact_id) ?? { name: d.customer, total: 0, count: 0 };
    c.total += Number(d.fee);
    c.count += 1;
    customers.set(d.contact_id, c);
  }
  const money = (n: number) => new Intl.NumberFormat(intl, { maximumFractionDigits: 0 }).format(n);
  return (
    <>
      <ControlPanel crumbs={[{ label: t("fleet.title"), href: "/fleet" }, { label: t("fleet.tabs.billing") }]} />
      <FleetTabs current="billing" rights={refs.rights} />
      <div className="flex flex-col gap-4 p-4">
        <p className="text-sm text-muted">
          {t(`fleet.billing.mode.${pending.mode}`)}{" "}
          <Link href="/settings/fleet" className="text-brand hover:underline">
            {t("fleet.billing.change")}
          </Link>
        </p>
        {pending.data.length === 0 ? (
          <div className="card">
            <EmptyState title={t("fleet.billing.none")} />
          </div>
        ) : (
          <>
            {pending.mode !== "off" && (
              <section className="card flex flex-col gap-2 p-4">
                <h2 className="font-semibold">{t("fleet.billing.byCustomer")}</h2>
                <ul className="divide-y divide-line">
                  {[...customers.entries()].map(([id, c]) => (
                    <li key={id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
                      <span className="flex-1 font-medium">{c.name}</span>
                      <span className="text-muted">{t("fleet.billing.count", { count: c.count })}</span>
                      <span className="font-medium">{money(c.total)}</span>
                      <FleetForm path="billing" label={t("fleet.billing.invoice")} inline>
                        <input type="hidden" name="entity_id" value={entityId} />
                        <input type="hidden" name="contact_id" value={id} />
                      </FleetForm>
                    </li>
                  ))}
                </ul>
                <FleetForm path="billing" label={t("fleet.billing.invoiceAll")} primary>
                  <input type="hidden" name="entity_id" value={entityId} />
                </FleetForm>
              </section>
            )}
            <section className="card">
              <table className="w-full text-sm">
                <thead className="text-left text-muted">
                  <tr className="border-b border-line">
                    <th className="px-4 py-2">{t("fleet.billing.delivery")}</th>
                    <th>{t("fleet.billing.customer")}</th>
                    <th>{t("fleet.billing.deliveredAt")}</th>
                    <th className="pe-4 text-right">{t("fleet.billing.fee")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {pending.data.map((d) => (
                    <tr key={d.id}>
                      <td className="px-4 py-2">
                        <Link href={`/fleet/deliveries/${d.id}`} className="text-brand hover:underline">
                          {d.number}
                        </Link>
                      </td>
                      <td>{d.customer}</td>
                      <td>{formatDateTime(d.delivered_at, intl)}</td>
                      <td className="pe-4 text-right">{money(Number(d.fee))}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          </>
        )}
      </div>
    </>
  );
}
