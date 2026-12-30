import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { ResourceList, type Search } from "@/app/apps/resource-list";
import { isAssociationPortalSlug } from "@/lib/association-portal-slug";
import { isAssociationAddon } from "@/lib/association-addons";
import { isAssociationAdminResource } from "@/lib/association-admin";

type Params = Promise<{ module: string; resource: string }>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { resource } = await params;
  return { title: resource.replace(/-/g, " ") };
}

export default async function ResourceListPage({ params, searchParams }: { params: Params; searchParams: Search }) {
  const { module, resource } = await params;
  if (module === "associations" && isAssociationPortalSlug(resource)) redirect(`/association/${resource}`);
  // The add-ons of an association only open under its own address: /association/<slug>/<add-on>.
  if (isAssociationAddon(module)) redirect("/apps/associations");
  // Members, dues, meetings… are managed in the portal by the members who hold the rights.
  if (!isAssociationAdminResource(module, resource)) redirect("/member/association");
  return <ResourceList module={module} resource={resource} searchParams={searchParams} />;
}
