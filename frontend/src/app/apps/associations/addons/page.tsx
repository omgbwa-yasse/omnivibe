import type { Metadata } from "next";
import Link from "next/link";
import { redirect, unstable_rethrow } from "next/navigation";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { schema } from "@/lib/apps";
import { listAssociations, type AssociationOption } from "@/lib/association-context";
import { associationPortalSlug } from "@/lib/association-portal-slug";
import { NoEntity, currentEntity } from "@/lib/entity";
import { ApiForbiddenError } from "@/lib/outlet";

export const metadata: Metadata = { title: "Add-ons" };

/** The administrator picks an association, then chooses its add-ons. */
export default async function AssociationsAddons() {
  const { locale } = await getT();
  const en = locale === "en";
  let rows: AssociationOption[];
  try {
    if (!(await schema("associations")).rights.manage) redirect("/member/association");
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    rows = await listAssociations(entity.id);
  } catch (error) {
    unstable_rethrow(error);
    if (error instanceof ApiForbiddenError) redirect("/member/association");
    return <ApiErrorState error={error instanceof NoEntity ? "No entity" : error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: "Associations", href: "/apps/associations" }, { label: "Add-ons" }]} />
      <div className="flex flex-col gap-4 p-4">
        <p className="max-w-3xl text-sm text-muted">
          {en
            ? "Add-ons extend what an association can do. Pick an association to choose its own."
            : "Les add-ons ajoutent des fonctionnalités à une association. Sélectionnez une association pour choisir les siens."}
        </p>
        {rows.length === 0 ? (
          <EmptyState
            title={en ? "No association yet" : "Aucune association pour le moment"}
            hint={en ? "Create an association first." : "Créez d’abord une association."}
          />
        ) : (
          <ul className="card divide-y divide-line">
            {rows.map((a) => (
              <li key={a.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                <span className="min-w-0 font-medium">{a.name}</span>
                <Link
                  href={`/association/${associationPortalSlug(a.name, a.id)}/addons`}
                  className="btn-secondary"
                  aria-label={`${en ? "Choose the add-ons" : "Choisir les add-ons"} : ${a.name}`}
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
