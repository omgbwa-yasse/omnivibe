import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { AddonSwitch } from "@/components/addon-switch";
import { ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { addonSlug, addonText } from "@/lib/association-addons";
import { associationAdmin } from "@/lib/association-scope";

import { switchAddon } from "./actions";

export const metadata: Metadata = { title: "Add-ons" };

/** The administrator chooses the add-ons of one association. */
export default async function AssociationAddonsPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const { locale } = await getT();
  const en = locale === "en";
  const home = `/association/${slug}`;
  const data = await associationAdmin(slug, "/addons");
  if (!data?.can_manage) redirect(home);
  const rows = data.addons
    .map((a) => ({ ...a, text: addonText(a, en) }))
    .sort((a, b) => a.text.name.localeCompare(b.text.name));
  const note = (a: (typeof rows)[number]) => {
    if (a.blocked === "entity") return en ? "Off for the whole entity" : "Désactivé pour toute l’entité";
    if (a.blocked === "party") return en ? "For political parties only" : "Réservé aux partis politiques";
    if (!a.requires.length) return "";
    const names = a.requires.map((name) => addonText({ name }, en).name).join(", ");
    return en ? `Works with: ${names}` : `Fonctionne avec : ${names}`;
  };
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Associations", href: "/apps/associations" },
          { label: "Add-ons", href: "/apps/associations/addons" },
          { label: data.association.name },
        ]}
      />
      <main className="flex flex-col gap-3 p-4">
        <p className="text-sm text-muted">
          {en
            ? "These choices only apply to this association. Switching an add-on off hides its data without deleting it."
            : "Ces choix ne concernent que cette association. Désactiver un add-on masque ses données sans les supprimer."}
        </p>
        <ul className="card divide-y divide-line">
          {rows.map((a) => (
            <li key={a.name} className="flex items-center justify-between gap-4 px-4 py-3">
              <div className="min-w-0">
                <p className="font-medium">{a.text.name}</p>
                <p className="text-sm text-muted">{a.text.hint}</p>
                {note(a) && <p className="mt-0.5 text-xs text-muted">{note(a)}</p>}
              </div>
              <div className="flex shrink-0 items-center gap-3">
                {a.enabled && (
                  <Link
                    href={`${home}/${addonSlug(a.name)}`}
                    className="btn-secondary"
                    aria-label={`${en ? "Open" : "Ouvrir"} ${a.text.name}`}
                  >
                    {en ? "Open" : "Ouvrir"}
                  </Link>
                )}
                <AddonSwitch
                  action={switchAddon}
                  record={data.association.id}
                  slug={slug}
                  addon={a.name}
                  label={a.text.name}
                  enabled={a.enabled}
                  disabled={a.blocked !== ""}
                />
              </div>
            </li>
          ))}
        </ul>
      </main>
    </>
  );
}
