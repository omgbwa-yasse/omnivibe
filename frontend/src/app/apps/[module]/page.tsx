import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";

import { menuResources } from "@/app/apps/menu-action";
import { ApiErrorState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { schema, type ModuleSchema } from "@/lib/apps";
import { appOf } from "@/lib/apps-catalog";
import { isAssociationAddon } from "@/lib/association-addons";
import { appsText } from "@/lib/apps-text";
import { NoEntity, currentEntity } from "@/lib/entity";

type Params = Promise<{ module: string }>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { locale } = await getT();
  const app = appOf((await params).module);
  return { title: app ? (locale === "en" ? app.en : app.fr) : "?" };
}

/** As in  , opening an app shows its main screen: the first kind of record of its daily work. */
export default async function ModuleHome({ params }: { params: Params }) {
  const { module } = await params;
  if (isAssociationAddon(module)) redirect("/apps/associations");
  if (!appOf(module)) notFound();
  const { locale } = await getT();
  const text = appsText(locale);
  let s: ModuleSchema;
  try {
    if (!(await currentEntity())) throw new NoEntity();
    s = await schema(module);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? text.noRight : error} />;
  }
  const { main, config } = await menuResources(s);
  const first = main[0] ?? config[0] ?? s.resources[0];
  if (!first) notFound();
  redirect(`/apps/${module}/${first.slug}`);
}
