import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { ProfileMatrix, type AppRights } from "./matrix";

export const metadata: Metadata = { title: "Profils et droits" };

/** Module 2 — F05: profiles of each installed app (Administrator, Manager, Reader, custom) × their rights. */
export default async function ProfilesPage() {
  const { locale } = await getT();
  const en = locale.startsWith("en");
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={en ? "No entity" : "Aucune entité"} />;
  let data: { data: AppRights[]; can: string[] };
  try {
    data = await request<{ data: AppRights[]; can: string[] }>("GET", `/access-profiles?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: en ? "Users" : "Utilisateurs", href: "/users" },
          { label: en ? "Profiles and rights" : "Profils et droits" },
        ]}
      />
      <div className="flex flex-col gap-3 p-4">
        <p className="max-w-3xl text-sm text-muted">
          {en
            ? "Each installed app has three standard profiles (Administrator, Manager, Reader) and may have custom ones. Tick the rights of a profile: every position holding it follows at once. Give profiles to positions in the "
            : "Chaque application installée a trois profils standard (Administrateur, Gestionnaire, Lecteur) et peut en avoir d'autres. Cochez les droits d'un profil : tous les postes qui le détiennent suivent aussitôt. Les profils se donnent aux postes dans l'"}
          <Link href="/organization" className="text-brand hover:underline">
            {en ? "organisation chart" : "organigramme"}
          </Link>
          .
        </p>
        <ProfileMatrix
          apps={data.data}
          entityId={entity.id}
          canManage={data.can.includes("users.manage_grants")}
          en={en}
        />
      </div>
    </>
  );
}
