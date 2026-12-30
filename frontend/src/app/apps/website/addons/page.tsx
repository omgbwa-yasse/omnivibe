import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Add-ons" };

type Site = { id: number; name: string; slug: string };

/** The administrator picks a site, then chooses its add-ons. */
export default async function SitesAddons() {
  const en = (await getT()).locale === "en";
  let sites: Site[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    sites = (await request<{ data: Site[] }>("GET", `/website/sites?entity=${entity.id}&limit=200`)).data;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: en ? "Website" : "Site web", href: "/apps/website/sites" }, { label: "Add-ons" }]}
      />
      <div className="flex flex-col gap-4 p-4">
        <p className="max-w-3xl text-sm text-muted">
          {en
            ? "Add-ons extend what a site can do. Pick a site to choose its own."
            : "Les add-ons ajoutent des fonctionnalités à un site. Sélectionnez un site pour choisir les siens."}
        </p>
        {sites.length === 0 ? (
          <EmptyState
            title={en ? "No site yet" : "Aucun site pour le moment"}
            action={
              <Link href="/apps/website/sites?new=1" className="btn-primary">
                {en ? "Create a site" : "Créer un site"}
              </Link>
            }
          />
        ) : (
          <ul className="card divide-y divide-line">
            {sites.map((s) => (
              <li key={s.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                <span className="min-w-0">
                  <span className="block font-medium">{s.name}</span>
                  <span className="block text-sm text-muted">/s/{s.slug}</span>
                </span>
                <Link
                  href={`/apps/website/addons/${s.id}`}
                  className="btn-secondary"
                  aria-label={`${en ? "Choose the add-ons" : "Choisir les add-ons"} : ${s.name}`}
                >
                  {en ? "Choose the add-ons" : "Choisir les add-ons"}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
