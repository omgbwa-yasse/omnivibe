import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { inventoryDetail } from "@/lib/fixed-assets";

import { closeInventory, recordCount } from "../../actions";
import { COUNT_TONE } from "../../status";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fixedAssets.tabs.inventories") };
}

/** Module 30 — counting sheet of one inventory; the "to check" items come first. */
export default async function InventoryPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ show?: string }>;
}) {
  const { id } = await params;
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let inv;
  try {
    inv = await inventoryDetail(id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const open = inv.state === "open" && inv.can.includes("fixed_assets.inventory");
  const show = sp.show === "all" ? "all" : "pending";
  const rows = inv.counts
    .filter((c) => show === "all" || c.status === "pending" || inv.state === "closed")
    .sort((x, y) => Number(x.status !== "pending") - Number(y.status !== "pending"));
  const done = inv.counts.length - inv.tally.pending;

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("fixedAssets.title"), href: "/fixed-assets" },
          { label: t("fixedAssets.tabs.inventories"), href: "/fixed-assets/inventories" },
          { label: inv.name },
        ]}
      >
        {open && (
          <SubmitForm
            action={closeInventory}
            label={t("fixedAssets.closeInventory")}
            confirm={t("fixedAssets.closeInventoryConfirm", { count: inv.tally.pending })}
          >
            <input type="hidden" name="id" value={inv.id} />
          </SubmitForm>
        )}
      </ControlPanel>
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(inv.state)}
          steps={flowSteps("inventory", String(inv.state), (v) => t(`fixedAssets.inventoryState.${v}`))}
        />
      </div>
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span>{new Date(inv.date).toLocaleDateString(intl)}</span>
          <span className="font-medium">{t("fixedAssets.progress", { done, total: inv.counts.length })}</span>
          <progress value={done} max={Math.max(inv.counts.length, 1)} className="h-2 w-40" aria-hidden />
          {inv.state === "open" && (
            <nav className="ml-auto flex gap-1" aria-label={t("fixedAssets.stateFilter")}>
              {(["pending", "all"] as const).map((s) => (
                <Link
                  key={s}
                  href={`/fixed-assets/inventories/${inv.id}${s === "all" ? "?show=all" : ""}`}
                  aria-current={show === s ? "page" : undefined}
                  className={show === s ? "btn-primary h-8" : "btn-secondary h-8"}
                >
                  {t(s === "all" ? "fixedAssets.filter.all" : "fixedAssets.onlyToCheck")}
                </Link>
              ))}
            </nav>
          )}
        </div>
        {rows.length === 0 ? (
          <EmptyState title={t("fixedAssets.allCounted")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{inv.name}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("fixedAssets.number")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.name")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.location")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.state")}
                  </th>
                  {open && (
                    <th scope="col" className="p-2">
                      <span className="sr-only">{t("fixedAssets.actions")}</span>
                    </th>
                  )}
                </tr>
              </thead>
              <tbody>
                {rows.map((c) => (
                  <tr key={c.id} className="border-b border-line">
                    <td className="p-2 font-mono text-xs">{c.number}</td>
                    <th scope="row" className="p-2 text-left font-normal">
                      <Link href={`/fixed-assets/${c.asset_id}`} className="text-brand hover:underline">
                        {c.name}
                      </Link>
                      {c.note && <div className="text-xs text-muted">{c.note}</div>}
                    </th>
                    <td className="p-2">
                      {c.location || "—"}
                      {c.location_seen && c.location_seen !== c.location && (
                        <div className="text-xs text-warning-text">→ {c.location_seen}</div>
                      )}
                    </td>
                    <td className="p-2">
                      <Badge tone={COUNT_TONE[c.status]}>{t(`fixedAssets.countStatus.${c.status}`)}</Badge>
                    </td>
                    {open && (
                      <td className="p-2">
                        <div className="flex gap-1">
                          <SubmitForm
                            action={recordCount}
                            tone="secondary"
                            label={t("fixedAssets.markFound")}
                            confirm={false}
                          >
                            <input type="hidden" name="id" value={c.id} />
                            <input type="hidden" name="status" value="found" />
                          </SubmitForm>
                          <SubmitForm action={recordCount} tone="secondary" label={t("fixedAssets.otherCount")}>
                            <input type="hidden" name="id" value={c.id} />
                            <Select
                              name="status"
                              label={t("fixedAssets.state")}
                              defaultValue="found"
                              options={(["found", "damaged", "missing"] as const).map((s) => ({
                                value: s,
                                label: t(`fixedAssets.countStatus.${s}`),
                              }))}
                            />
                            <Field
                              name="location_seen"
                              label={t("fixedAssets.locationSeen")}
                              defaultValue={c.location}
                            />
                            <Field name="note" label={t("fixedAssets.note")} />
                          </SubmitForm>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
