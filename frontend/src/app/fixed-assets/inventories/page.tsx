import type { Metadata } from "next";
import Link from "next/link";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { inventoriesOf } from "@/lib/fixed-assets";

import { openInventory } from "../actions";
import { AssetTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fixedAssets.tabs.inventories") };
}

/** Module 30 — physical inventories (RG08). */
export default async function InventoriesPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let list;
  try {
    list = await inventoriesOf(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const create = list.can.includes("fixed_assets.inventory") && (
    <SubmitForm action={openInventory} label={t("fixedAssets.newInventory")}>
      <input type="hidden" name="entity_id" value={entity.id} />
      <p className="text-sm text-muted">{t("fixedAssets.inventoryHint")}</p>
      <Field
        name="name"
        label={t("fixedAssets.name")}
        required
        defaultValue={t("fixedAssets.inventoryDefault", { year: new Date().getFullYear() })}
      />
      <Field
        name="date"
        type="date"
        label={t("fixedAssets.date")}
        defaultValue={new Date().toISOString().slice(0, 10)}
      />
      <Field name="location" label={t("fixedAssets.location")} hint={t("fixedAssets.inventoryLocationHint")} />
    </SubmitForm>
  );
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("fixedAssets.title"), href: "/fixed-assets" },
          { label: t("fixedAssets.tabs.inventories") },
        ]}
      >
        {create}
      </ControlPanel>
      <AssetTabs current="inventories" />
      <div className="flex flex-col gap-4 p-4">
        {list.data.length === 0 ? (
          <EmptyState title={t("fixedAssets.noInventory")} action={create || undefined} />
        ) : (
          <ul className="card divide-y divide-line text-sm">
            {list.data.map((i) => (
              <li key={i.id} className="flex flex-wrap items-center gap-3 p-3">
                <Link href={`/fixed-assets/inventories/${i.id}`} className="font-medium text-brand hover:underline">
                  {i.name}
                </Link>
                <span className="text-muted">{new Date(i.date).toLocaleDateString(intl)}</span>
                {i.location && <span className="text-muted">{i.location}</span>}
                <Badge tone={i.state === "open" ? "info" : "neutral"}>
                  {t(`fixedAssets.inventoryState.${i.state}`)}
                </Badge>
                <span className="ml-auto flex gap-2">
                  <Badge tone="success">{t("fixedAssets.found", { count: i.tally.found + i.tally.damaged })}</Badge>
                  {i.tally.pending > 0 && (
                    <Badge tone="neutral">{t("fixedAssets.toCheck", { count: i.tally.pending })}</Badge>
                  )}
                  {i.tally.missing > 0 && (
                    <Badge tone="danger">{t("fixedAssets.missingCount", { count: i.tally.missing })}</Badge>
                  )}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
