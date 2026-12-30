import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { Composer, type Target } from "./composer";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).locale === "en" ? "New post" : "Nouvelle publication" };
}

export default async function NewPost() {
  const en = (await getT()).locale === "en";
  let board: { targets: Target[]; approval: boolean; can_compose: boolean };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    board = await request("GET", `/marketing_social_publish/board?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!board.can_compose || !board.targets.length) redirect("/marketing/social");
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Marketing", href: "/apps/marketing" },
          { label: en ? "Social networks" : "Réseaux sociaux", href: "/marketing/social" },
          { label: en ? "New post" : "Nouvelle publication" },
        ]}
      />
      <div className="mx-auto w-full max-w-2xl p-4">
        <Composer targets={board.targets} approval={board.approval} en={en} />
      </div>
    </>
  );
}
