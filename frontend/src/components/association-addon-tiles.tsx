import Link from "next/link";
import { Settings2 } from "lucide-react";

import { EmptyState } from "@/components/ui";
import { addonSlug, addonText, type AssociationAddon } from "@/lib/association-addons";

/** Add-ons switched on for one association; each opens under the association's own address. */
export function AssociationAddonTiles({ addons, home, en }: { addons: AssociationAddon[]; home: string; en: boolean }) {
  const on = addons
    .filter((a) => a.enabled)
    .map((a) => ({ ...a, text: addonText(a, en) }))
    .sort((a, b) => a.text.name.localeCompare(b.text.name));
  const manage = (
    <Link href={`${home}/addons`} className="btn-secondary">
      <Settings2 className="size-4" aria-hidden />
      {en ? "Choose the add-ons" : "Choisir les add-ons"}
    </Link>
  );
  if (!on.length)
    return (
      <EmptyState
        title={en ? "No add-on is on for this association" : "Aucun add-on n’est activé pour cette association"}
        action={manage}
      />
    );
  return (
    <section className="flex flex-col gap-3" aria-labelledby="association-addons">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="association-addons" className="text-base font-semibold">
          Add-ons
        </h2>
        {manage}
      </div>
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {on.map((a) => (
          <li key={a.name}>
            <Link href={`${home}/${addonSlug(a.name)}`} className="card block h-full p-4 hover:border-brand">
              <span className="block font-medium">{a.text.name}</span>
              <span className="mt-1 block text-sm text-muted">{a.text.hint}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
