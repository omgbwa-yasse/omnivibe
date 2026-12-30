import { notFound, redirect } from "next/navigation";

import { ApiErrorState } from "@/components/ui";
import { associationIdOf, listedIn, manageSchema, type ManageSchema } from "@/lib/association-manage";
import { ApiForbiddenError } from "@/lib/outlet";

/** Opens the first list the member manages. */
export default async function ManageHome({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const id = associationIdOf(slug);
  if (!id) notFound();
  let s: ManageSchema;
  try {
    s = await manageSchema(id);
  } catch (error) {
    if (error instanceof ApiForbiddenError) redirect(`/association/${slug}`);
    return <ApiErrorState error={error} />;
  }
  const first = listedIn(s, s.areas[0])[0] ?? s.resources[0];
  redirect(first ? `/association/${slug}/manage/${first.slug}` : `/association/${slug}`);
}
