import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { ASSET_TONE, assets, helpdeskRefs, type AssetRow } from "@/lib/helpdesk";
import { formatDate } from "@/lib/labels";

import { HelpdeskTabs } from "../tabs";
import { AssetActions, AssetForm } from "./forms";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("helpdesk.tabs.assets") };
}

/** F10, F11 — IT inventory; employees see the assets they hold, asset managers everything. */
export default async function AssetsPage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: AssetRow[] = [];
  let entityId = 0;
  let types: { value: number; label: string }[] = [];
  let members: Member[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const [list, refs] = await Promise.all([
      assets({ entity: entity.id, q: sp.q, limit: 200 }),
      helpdeskRefs(entity.id),
    ]);
    rows = list.data;
    types = refs.asset_types.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.label }));
    members = await entityMembers(entity.id).catch(() => []);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("helpdesk.title"), href: "/helpdesk" }, { label: t("helpdesk.tabs.assets") }]}
      >
        <form role="search" className="w-60">
          <label htmlFor="q" className="sr-only">
            {t("helpdesk.search")}
          </label>
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={sp.q}
            placeholder={t("helpdesk.search")}
            className="input"
          />
        </form>
      </ControlPanel>
      <HelpdeskTabs current="assets" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("helpdesk.asset.new")}>
          <AssetForm entityId={entityId} types={types} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        {rows.length === 0 ? (
          <div className="card h-fit">
            <EmptyState title={t("helpdesk.asset.empty")} />
          </div>
        ) : (
          <ul className="card h-fit divide-y divide-line">
            {rows.map((a) => (
              <li key={a.id} className="flex flex-col gap-2 px-4 py-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-medium">
                      <span className="font-mono">{a.tag}</span> · {a.name}
                    </p>
                    <p className="text-sm text-muted">
                      {a.type_label}
                      {a.serial_number && ` · ${a.serial_number}`}
                      {a.holder_name && ` · ${a.holder_name}`}
                      {a.warranty_until && ` · ${t("helpdesk.asset.warranty")} ${formatDate(a.warranty_until, intl)}`}
                    </p>
                  </div>
                  <Badge tone={ASSET_TONE[a.status]}>{t(`helpdesk.asset.status.${a.status}`)}</Badge>
                </div>
                {a.status !== "retired" && <AssetActions asset={a} members={members} />}
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
