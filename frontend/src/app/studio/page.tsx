import type { Metadata } from "next";
import Link from "next/link";

import { Badge } from "@/components/badge";
import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request, studioMarketplace, studioModules, type Me } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { InstallForm, ModerationForm, NewModuleForm } from "./forms";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("studio.title") };
}

/** Module 81 — my Studio modules, marketplace, moderation queue. */
export default async function StudioPage() {
  const { t } = await getT();
  let entityId: number;
  let data: Awaited<ReturnType<typeof studioModules>>;
  let market: Awaited<ReturnType<typeof studioMarketplace>>;
  let me: Me;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [data, market, me] = await Promise.all([
      studioModules(entity.id),
      studioMarketplace(),
      request<Me>("GET", "/auth/me"),
    ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("studio.title") }]}>
        <AddonLink addon="studio_maps" href="/studio/maps" label="Cartes" />
        <AddonLink addon="studio_portal" href="/apps/studio_portal" label="Portail client" />
      </ControlPanel>
      <div className="grid gap-4 p-4">
        <p className="text-sm text-muted">{t("studio.intro")}</p>
        <section className="card p-4" aria-labelledby="st-mine">
          <h2 id="st-mine" className="mb-3 text-lg font-semibold">
            {t("studio.myModules")}
          </h2>
          {data.modules.length === 0 ? (
            <EmptyState title={t("studio.none")} />
          ) : (
            <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {data.modules.map((m) => (
                <li key={m.id} className="rounded-md border border-line p-3">
                  <p className="flex items-center gap-2 font-semibold">
                    {m.name}
                    <Badge tone={m.origin === "local" ? "brand" : "info"}>
                      {m.origin === "local" ? t("studio.local") : t("studio.installed")}
                    </Badge>
                  </p>
                  <p className="text-xs text-muted">
                    {m.code} · v{m.version} · {m.license}
                  </p>
                  <div className="mt-2 flex gap-3 text-sm">
                    <Link href={`/studio/${m.code}`} className="text-brand hover:underline">
                      {m.editable ? t("studio.design") : t("studio.open")}
                    </Link>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
        {data.can_design && (
          <section className="card p-4" aria-labelledby="st-new">
            <h2 id="st-new" className="mb-3 text-lg font-semibold">
              {t("studio.newModule")}
            </h2>
            <NewModuleForm entityId={entityId} />
          </section>
        )}
        <section className="card p-4" aria-labelledby="st-market">
          <h2 id="st-market" className="mb-1 text-lg font-semibold">
            {t("studio.marketplace")}
          </h2>
          <p className="mb-3 text-sm text-muted">{t("studio.marketplaceHelp")}</p>
          <ul className="mb-3 divide-y divide-line">
            {market.published.map((p) => (
              <li key={p.id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
                <span className="font-medium">{p.name}</span>
                <span className="text-muted">
                  v{p.version} · {p.license} · {t("studio.publisher", { fp: p.fingerprint })} ·{" "}
                  {t("studio.installs", { n: p.installs })}
                </span>
                <a href={`/studio/packages/${p.id}`} className="text-brand hover:underline">
                  .omnipkg.json
                </a>
                <span className="ms-auto">
                  <InstallForm entityId={entityId} packageId={p.id} />
                </span>
              </li>
            ))}
          </ul>
          <h3 className="mb-1 text-sm font-medium">{t("studio.importFile")}</h3>
          <InstallForm entityId={entityId} />
        </section>
        {me.is_superuser && market.review && market.review.length > 0 && (
          <section className="card p-4" aria-labelledby="st-review">
            <h2 id="st-review" className="mb-3 text-lg font-semibold">
              {t("studio.review")}
            </h2>
            <ul className="divide-y divide-line">
              {market.review.map((p) => (
                <li key={p.id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
                  <span className="font-medium">
                    {p.name} v{p.version}
                  </span>
                  <a href={`/studio/packages/${p.id}`} className="text-brand hover:underline">
                    {t("studio.inspect")}
                  </a>
                  <span className="ms-auto">
                    <ModerationForm packageId={p.id} />
                  </span>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </>
  );
}
