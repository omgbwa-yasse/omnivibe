import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { ArrowRight, IdCard, UsersRound } from "lucide-react";

import { AssociationPortalView, type AssociationMembership } from "@/components/association-portal-view";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { schema } from "@/lib/apps";
import { request } from "@/lib/api";
import { associationPortalSlug } from "@/lib/association-portal-slug";
import { ApiForbiddenError, ApiNotFoundError } from "@/lib/outlet";

type MemberHome = { accounts: AssociationMembership[] };

export async function AssociationMemberPortal({
  slug,
  admin,
}: {
  slug?: string;
  /** Administrator view of this association (its add-ons), shown above his own member space. */
  admin?: { name: string; content: React.ReactNode };
}) {
  const { locale } = await getT();
  const en = locale === "en";
  const canManage = async (module: string) => {
    try {
      return (await schema(module)).rights.manage;
    } catch (error) {
      if (error instanceof ApiForbiddenError || error instanceof ApiNotFoundError) return false;
      throw error;
    }
  };
  let canManageAssociations: boolean;
  let canManagePortal: boolean;
  try {
    [canManageAssociations, canManagePortal] = await Promise.all([
      canManage("associations"),
      canManage("associations_portal"),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }

  let home: MemberHome | null = null;
  let portalNotInstalled = false;
  try {
    home = await request<MemberHome>("GET", "/associations_portal/me");
  } catch (error) {
    if (error instanceof ApiNotFoundError) portalNotInstalled = true;
    else return <ApiErrorState error={error} />;
  }
  if (!slug && home?.accounts.length === 1) {
    const account = home.accounts[0];
    redirect(`/association/${associationPortalSlug(account.association.name, account.association.id)}`);
  }
  const selected = slug
    ? home?.accounts.find(
        (account) => associationPortalSlug(account.association.name, account.association.id) === slug,
      )
    : undefined;
  if (slug && admin && !selected)
    return (
      <>
        <ControlPanel crumbs={[{ label: "Associations", href: "/apps/associations" }, { label: admin.name }]} />
        <main className="p-4">{admin.content}</main>
      </>
    );
  if (slug && !portalNotInstalled && !selected) notFound();
  const accounts = selected ? [selected] : (home?.accounts ?? []);
  const primary = selected ?? accounts[0];
  const title = primary
    ? primary.membership.section
      ? `${primary.association.name} / ${primary.membership.section}`
      : primary.association.name
    : en
      ? "My association"
      : "Mon association";

  return (
    <>
      <ControlPanel
        crumbs={
          selected
            ? [
                { label: en ? "My associations" : "Mes associations", href: "/member/association" },
                { label: selected.association.name },
              ]
            : [{ label: title }]
        }
      />
      <main className="flex w-full flex-col gap-5 p-4">
        {admin?.content}
        {portalNotInstalled ? (
          <EmptyState
            title={en ? "The member portal is not enabled" : "Le portail adhérent n’est pas activé"}
            hint={
              en
                ? "Ask your association administrator to enable the Association member portal add-on."
                : "Demandez à l’administrateur de votre association d’activer l’extension Portail adhérent associatif."
            }
          />
        ) : !accounts.length ? (
          <EmptyState
            title={en ? "No active member account is linked to your login" : "Aucun compte adhérent actif n’est lié à votre connexion"}
            hint={
              canManageAssociations
                ? en
                  ? "You are signed in with association-management access, but this login is not linked to a member record. Switching organizations does not create that link. The user account and member record must share an email address; add one under Users first if the login has none."
                  : "Votre compte peut gérer les associations, mais il n’est relié à aucune fiche adhérent. Changer d’organisation ne crée pas ce lien. Le compte utilisateur et la fiche doivent avoir la même adresse e-mail; si le compte n’en a pas, ajoutez-en une dans Utilisateurs."
                : en
                  ? "Ask an association administrator to link your user account to your member record. Switching organizations does not create that link."
                  : "Demandez à un responsable de relier votre compte à votre fiche adhérent. Changer d’organisation ne crée pas ce lien."
            }
            action={
              canManageAssociations || canManagePortal ? (
                <div className="flex flex-wrap justify-center gap-2">
                  {canManagePortal && (
                    <Link href="/apps/associations/access" className="btn-primary">
                      <IdCard className="size-4" aria-hidden />
                      {en ? "Link a member account" : "Lier un compte adhérent"}
                    </Link>
                  )}
                  {canManageAssociations && (
                    <Link href="/apps/associations" className="btn-secondary">
                      <UsersRound className="size-4" aria-hidden />
                      {en ? "Open association management" : "Ouvrir la gestion des associations"}
                      <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                    </Link>
                  )}
                </div>
              ) : null
            }
          />
        ) : (
          <AssociationPortalView accounts={accounts} locale={locale} canAdmin={canManageAssociations} />
        )}
      </main>
    </>
  );
}
