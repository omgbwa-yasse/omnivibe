import type { Metadata } from "next";

import { ResourceList, type Search } from "@/app/apps/resource-list";
import { addonModule } from "@/lib/association-addons";
import { associationScope } from "@/lib/association-scope";

type Params = Promise<{ slug: string; feature: string; resource: string }>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: (await params).resource.replace(/-/g, " ") };
}

export default async function AssociationAddonList({ params, searchParams }: { params: Params; searchParams: Search }) {
  const { slug, feature, resource } = await params;
  const scope = await associationScope(slug, feature, `/${resource}`);
  return <ResourceList module={addonModule(feature)} resource={resource} searchParams={searchParams} scope={scope} />;
}
