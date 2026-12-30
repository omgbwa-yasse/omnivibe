import type { Metadata } from "next";

import { RecordView } from "@/app/apps/record-view";
import { addonModule } from "@/lib/association-addons";
import { associationScope } from "@/lib/association-scope";

type Params = Promise<{ slug: string; feature: string; resource: string; id: string }>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { resource, id } = await params;
  return { title: `${resource.replace(/-/g, " ")} #${id}` };
}

export default async function AssociationAddonRecord({ params }: { params: Params }) {
  const { slug, feature, resource, id } = await params;
  const scope = await associationScope(slug, feature, `/${resource}/${id}`);
  return <RecordView module={addonModule(feature)} resource={resource} id={id} scope={scope} />;
}
