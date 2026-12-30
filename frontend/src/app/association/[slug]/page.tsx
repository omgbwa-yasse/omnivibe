import type { Metadata } from "next";
import { unstable_rethrow } from "next/navigation";

import { AssociationMemberPortal } from "@/components/association-member-portal";
import { ApiErrorState } from "@/components/ui";
import { associationAdmin, type AssociationAdmin } from "@/lib/association-scope";

export const metadata: Metadata = { title: "Association" };

/** Home of one association: the member space. An administrator who is not a member goes to its add-ons. */
export default async function AssociationPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  let data: AssociationAdmin | null;
  try {
    data = await associationAdmin(slug);
  } catch (error) {
    unstable_rethrow(error);
    return <ApiErrorState error={error} />;
  }
  return <AssociationMemberPortal slug={slug} adminHome={data?.can_manage ? `/association/${slug}/addons` : undefined} />;
}
