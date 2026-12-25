import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { customers, fieldRefs, sites, type SiteRow } from "@/lib/field";

import { SiteForm } from "../forms";
import { FieldTabs } from "../tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("field.tabs.sites") };
}

/** F01 — customer sites (address, GPS, access notes). */
export default async function SitesPage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const sp = await searchParams;
  const { t } = await getT();
  let rows: SiteRow[] = [];
  let entityId = 0;
  let manage = false;
  let custs: { value: string; label: string }[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const refs = await fieldRefs(entity.id);
    manage = refs.rights.manage;
    const [list, c] = await Promise.all([
      sites({ entity: entity.id, q: sp.q, limit: 200 }),
      manage ? customers(entity.id) : [],
    ]);
    rows = list.data;
    custs = c.map((x) => ({ value: x.id, label: x.name }));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel favorites crumbs={[{ label: t("field.title"), href: "/field" }, { label: t("field.tabs.sites") }]}>
        <form role="search" className="w-60">
          <label htmlFor="q" className="sr-only">
            {t("field.search")}
          </label>
          <input id="q" name="q" type="search" defaultValue={sp.q} placeholder={t("field.search")} className="input" />
        </form>
      </ControlPanel>
      <FieldTabs current="sites" />
      <div className="flex justify-end px-4 pt-4">
        {manage && (
          <DialogSlot label={t("field.site.new")}>
            <SiteForm entityId={entityId} customers={custs} />
          </DialogSlot>
        )}
      </div>
      <div className="grid gap-4 p-4">
        {rows.length === 0 ? (
          <div className="card h-fit">
            <EmptyState title={t("field.site.empty")} />
          </div>
        ) : (
          <ul className="card h-fit divide-y divide-line">
            {rows.map((s) => (
              <li key={s.id} className="px-4 py-3">
                <details>
                  <summary className="cursor-pointer">
                    <span className="font-medium">{s.name}</span>
                    <span className="text-sm text-muted">
                      {" "}
                      · {s.customer_name}
                      {s.city && ` · ${s.city}`}
                      {s.latitude && " · GPS"}
                    </span>
                  </summary>
                  {manage ? (
                    <div className="mt-3 max-w-md">
                      <SiteForm entityId={entityId} site={s} />
                    </div>
                  ) : (
                    <p className="mt-2 text-sm">
                      {[s.address, s.city].filter(Boolean).join(", ")} {s.phone && `· ${s.phone}`}
                    </p>
                  )}
                </details>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
