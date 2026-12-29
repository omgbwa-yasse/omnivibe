import type { Metadata } from "next";

import { AssociationMemberPortal } from "@/components/association-member-portal";
import { getT } from "@/i18n/server";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Association portal" : "Portail associatif" };
}

export default async function AssociationSlugPortalPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  return <AssociationMemberPortal slug={slug} />;
}
