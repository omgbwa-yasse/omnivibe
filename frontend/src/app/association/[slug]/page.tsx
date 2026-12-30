import type { Metadata } from "next";

import { AssociationAddonTiles } from "@/components/association-addon-tiles";
import { AssociationMemberPortal } from "@/components/association-member-portal";
import { ApiErrorState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { associationAdmin, type AssociationAdmin } from "@/lib/association-scope";
import { unstable_rethrow } from "next/navigation";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Association" : "Association" };
}

/** Home of one association: its add-ons for the administrators, the member space for its members. */
export default async function AssociationPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const { locale } = await getT();
  let data: AssociationAdmin | null;
  try {
    data = await associationAdmin(slug);
  } catch (error) {
    unstable_rethrow(error);
    return <ApiErrorState error={error} />;
  }
  const admin = data?.can_manage
    ? {
        name: data.association.name,
        content: <AssociationAddonTiles addons={data.addons} home={`/association/${slug}`} en={locale === "en"} />,
      }
    : undefined;
  return <AssociationMemberPortal slug={slug} admin={admin} />;
}
