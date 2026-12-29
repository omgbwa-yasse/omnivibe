import type { Metadata } from "next";

import { AssociationMemberPortal } from "@/components/association-member-portal";
import { getT } from "@/i18n/server";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "My association" : "Mon association" };
}

export default function MemberAssociationPage() {
  return <AssociationMemberPortal />;
}
