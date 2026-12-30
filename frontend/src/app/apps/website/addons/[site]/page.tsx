import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { AddonSwitch } from "@/components/addon-switch";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { ApiNotFoundError } from "@/lib/outlet";
import { type SiteAddon, siteAddonText } from "@/lib/site-addons";

import { switchSiteAddon } from "./actions";

export const metadata: Metadata = { title: "Add-ons" };

type Data = { site: { id: number; name: string; slug: string }; can_manage: boolean; addons: SiteAddon[] };

/** The administrator chooses the add-ons of one site. */
export default async function SiteAddonsPage({ params }: { params: Promise<{ site: string }> }) {
  const { site } = await params;
  if (!/^\d+$/.test(site)) notFound();
  const en = (await getT()).locale === "en";
  let data: Data;
  try {
    data = await request<Data>("GET", `/website/sites/${site}/addons`);
  } catch (error) {
    if (error instanceof ApiNotFoundError) notFound();
    return <ApiErrorState error={error} />;
  }
  const rows = data.addons
    .map((a) => ({ ...a, text: siteAddonText(a, en) }))
    .sort((a, b) => a.text.name.localeCompare(b.text.name));
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: en ? "Website" : "Site web", href: "/apps/website/sites" },
          { label: "Add-ons", href: "/apps/website/addons" },
          { label: data.site.name },
        ]}
        actions={
          <Link href={`/website-editor?site=${data.site.id}`} className="btn-secondary">
            {en ? "Edit the site" : "Modifier le site"}
          </Link>
        }
      />
      <div className="flex flex-col gap-3 p-4">
        <p className="max-w-3xl text-sm text-muted">
          {en
            ? "These choices only apply to this site. Switching an add-on off takes its blocks off the site at once, without deleting anything."
            : "Ces choix ne concernent que ce site. Désactiver un add-on retire aussitôt ses blocs du site, sans rien supprimer."}
        </p>
        <ul className="card divide-y divide-line">
          {rows.map((a) => (
            <li key={a.name} className="flex items-center justify-between gap-4 px-4 py-3">
              <div className="min-w-0">
                <p className="font-medium">{a.text.name}</p>
                <p className="text-sm text-muted">{a.text.hint}</p>
                {a.blocked && (
                  <p className="mt-0.5 text-xs text-muted">
                    {en ? "Off for the whole entity" : "Désactivé pour toute l’entité"}
                  </p>
                )}
              </div>
              <div className="flex shrink-0 items-center gap-3">
                {/* Kept when the add-on is off for the site: what was already received still has to be handled. */}
                {a.text.records && !a.blocked && (
                  <Link href={a.text.href} className="btn-secondary" aria-label={`${a.text.records} : ${a.text.name}`}>
                    {a.text.records}
                  </Link>
                )}
                <AddonSwitch
                  action={switchSiteAddon}
                  record={data.site.id}
                  addon={a.name}
                  label={a.text.name}
                  enabled={a.enabled}
                  disabled={a.blocked !== "" || !data.can_manage}
                />
              </div>
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
