import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { schema } from "@/lib/apps";
import { listAssociations, type AssociationOption } from "@/lib/association-context";
import { associationPortalSlug } from "@/lib/association-portal-slug";
import type { AssociationAdmin } from "@/lib/association-scope";
import { NoEntity, currentEntity } from "@/lib/entity";
import { ApiForbiddenError } from "@/lib/outlet";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Accounts, profiles and rights" : "Comptes, profils et droits" };
}

/** Whether the member portal is switched on for the association: its accounts and rights live in it. */
const portalOn = (id: number) =>
  request<AssociationAdmin>("GET", `/associations/associations/${id}/addons`)
    .then((a) => a.addons.some((x) => x.name === "associations_portal" && x.enabled))
    .catch(() => false);

/** Who can do what, association by association: the accounts, the rights, and the profiles they share. */
export default async function AssociationAccess() {
  const { locale } = await getT();
  const en = locale === "en";
  let rows: (AssociationOption & { home: string; portal: boolean })[];
  try {
    if (!(await schema("associations")).rights.manage) redirect("/member/association");
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    rows = await Promise.all(
      (await listAssociations(entity.id)).map(async (a) => ({
        ...a,
        home: `/association/${associationPortalSlug(a.name, a.id)}`,
        portal: await portalOn(a.id),
      })),
    );
  } catch (error) {
    if (error instanceof ApiForbiddenError) redirect("/member/association");
    if (error instanceof Error && "digest" in error) throw error; // redirect()
    return <ApiErrorState error={error instanceof NoEntity ? "No entity" : error} />;
  }
  const shared = rows.find((a) => a.portal);
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Associations", href: "/apps/associations" },
          { label: en ? "Accounts, profiles and rights" : "Comptes, profils et droits" },
        ]}
        actions={
          shared && (
            <Link href={`${shared.home}/portal/profiles`} className="btn-secondary whitespace-nowrap">
              {en ? "Profiles" : "Profils"}
            </Link>
          )
        }
      />
      <div className="flex flex-col gap-4 p-4">
        <p className="max-w-3xl text-sm text-muted">
          {en
            ? "Link each member to an account, then give managers a profile. The profiles are shared by all associations. Managers run their association from the portal and can delegate part of their rights."
            : "Reliez chaque adhérent à un compte, puis donnez un profil aux gestionnaires. Les profils sont communs à toutes les associations. Les gestionnaires animent leur association depuis le portail et peuvent déléguer une partie de leurs droits."}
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
                {a.portal ? (
                  <span className="flex flex-wrap gap-2">
                    <Link href={`${a.home}/portal/accounts`} className="btn-secondary">
                      {en ? "Accounts" : "Comptes"}
                    </Link>
                    <Link href={`${a.home}/portal/rights`} className="btn-secondary">
                      {en ? "Rights" : "Droits"}
                    </Link>
                  </span>
                ) : (
                  <Link href={`${a.home}/addons`} className="btn-secondary">
                    {en ? "Turn on the member portal" : "Activer le portail adhérent"}
                  </Link>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
