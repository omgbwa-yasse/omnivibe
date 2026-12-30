import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { RecordView } from "@/app/apps/record-view";
import { detail } from "@/lib/apps";
import { isAssociationAdminResource } from "@/lib/association-admin";
import { isAssociationAddon, addonSlug } from "@/lib/association-addons";

type Params = Promise<{ module: string; resource: string; id: string }>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { resource, id } = await params;
  return { title: `${resource.replace(/-/g, " ")} #${id}` };
}

export default async function RecordPage({ params }: { params: Params }) {
  const { module, resource, id } = await params;
  if (isAssociationAddon(module)) {
    // Links kept elsewhere (activities, notifications) are sent to the address of the record's association.
    const row = await detail(`${module}/${resource}`, id).catch(() => null);
    const association = Number(row?._association_id);
    redirect(association ? `/association/a-${association}/${addonSlug(module)}/${resource}/${id}` : "/apps/associations");
  }
  if (!isAssociationAdminResource(module, resource)) {
    const row = await detail(`${module}/${resource}`, id).catch(() => null);
    const association = Number(row?._association_id ?? row?.association_id);
    redirect(association ? `/association/a-${association}/manage/${resource}/${id}` : "/member/association");
  }
  return <RecordView module={module} resource={resource} id={id} />;
}
