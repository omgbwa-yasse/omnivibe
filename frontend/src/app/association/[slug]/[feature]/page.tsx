import { notFound, redirect, unstable_rethrow } from "next/navigation";

import { menuResources } from "@/app/apps/menu-action";
import { ApiErrorState } from "@/components/ui";
import { schema, type ModuleSchema } from "@/lib/apps";
import { addonModule } from "@/lib/association-addons";
import { associationScope, type AssociationScope } from "@/lib/association-scope";

import { PartyForum } from "../party-forum";

/** Core records of the module, not add-ons: the sections are structure, the others are managed in the portal. */
const CORE = new Set(["members", "sections", "meetings", "activities"]);

/** /association/<slug>/<add-on>: opens the first list of the add-on, for this association only. */
export default async function AssociationAddonPage({
  params,
  searchParams,
}: {
  params: Promise<{ slug: string; feature: string }>;
  searchParams: Promise<{ topic?: string }>;
}) {
  const { slug, feature } = await params;
  if (CORE.has(feature))
    redirect(feature === "sections" ? "/apps/associations/sections" : `/association/${slug}/manage/${feature}`);
  let scope: AssociationScope;
  let s: ModuleSchema | null;
  try {
    scope = await associationScope(slug, feature);
    // The party forum has its own screen, not the generic lists.
    s = feature === "party_forum" ? null : await schema(addonModule(feature));
  } catch (error) {
    unstable_rethrow(error);
    return <ApiErrorState error={error} />;
  }
  if (!s) return <PartyForum scope={scope} topicId={(await searchParams).topic} />;
  const { main, config } = await menuResources(s);
  const first = main[0] ?? config[0] ?? s.resources[0];
  if (!first) notFound();
  redirect(`${scope.base}/${first.slug}`);
}
