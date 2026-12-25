import type { Metadata } from "next";

import { AiTabs, aiSettingsCrumbs, aiTitle } from "@/components/ai-tabs";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ShellApp } from "./shell-app";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: `Diagnostic · ${aiTitle(locale)}` };
}

/** Module 139 — the command console the AI uses, open to the user with the same rights. */
export default async function AiShellPage() {
  const { locale } = await getT();
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? "No entity" : error} />;
  }
  return (
    <>
      <ControlPanel crumbs={aiSettingsCrumbs(locale, "Diagnostic", locale === "en" ? "Settings" : "Paramètres")} />
      <AiTabs current="diagnostic" lang={locale} />
      <ShellApp entityId={entityId} lang={locale === "en" ? "en" : "fr"} />
    </>
  );
}
