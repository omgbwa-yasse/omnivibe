import { redirect } from "next/navigation";

/** Former address of an association. */
export default async function FormerAssociationPage({ params }: { params: Promise<{ slug: string[] }> }) {
  redirect(`/association/${(await params).slug[0]}`);
}
