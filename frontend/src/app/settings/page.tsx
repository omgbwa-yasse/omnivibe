import type { Metadata } from "next";
import Link from "next/link";
import { ListTree, Settings2 } from "lucide-react";

import { AI_SETTINGS } from "@/components/ai-tabs";
import { ModuleIcon } from "@/components/module-icon";
import { IconStylePicker } from "@/components/icon-style-picker";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { listModules, request, type ModuleRow } from "@/lib/api";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("config.title") };
}

/** Entry point of module configuration: one card per loaded business module. */
export default async function SettingsIndex() {
  const { t, locale: lang } = await getT();
  let modules: ModuleRow[];
  let canEditIcons = false;
  try {
    modules = (await listModules()).filter((m) => m.kind === "module");
    canEditIcons = (await request<{ can_edit: boolean }>("GET", "/config/icon-style")).can_edit;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("config.title") }]} />
      <div className="p-4">
        <h1 className="mb-1 text-xl font-medium">{t("config.title")}</h1>
        <p className="mb-4 text-sm text-muted">{t("config.intro")}</p>
        <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {modules.map((m) => (
            <li key={m.name}>
              <Link href={`/settings/${m.name}`} className="card flex items-center gap-3 p-4 hover:border-brand">
                <ModuleIcon name={m.name} />
                <span className="flex-1 font-medium">{t(`apps.${m.name}`, { defaultValue: m.label })}</span>
                <Settings2 className="size-4 text-muted" aria-hidden />
              </Link>
            </li>
          ))}
        </ul>
        <section aria-labelledby="value-domains" className="mt-6">
          <h2 id="value-domains" className="mb-2 font-medium">
            {lang === "en" ? "Value domains" : "Domaines de valeur"}
          </h2>
          <Link
            href="/settings/domaines-valeur"
            className="card flex items-center gap-3 p-4 hover:border-brand sm:max-w-md"
          >
            <ListTree className="size-5 text-brand" aria-hidden />
            <span className="flex-1">
              <span className="block font-medium">
                {lang === "en" ? "All value lists" : "Toutes les listes de valeurs"}
              </span>
              <span className="text-sm text-muted">
                {lang === "en"
                  ? "Types, categories and natures of every application, by module"
                  : "Types, catégories et natures de toutes les applications, classés par module"}
              </span>
            </span>
          </Link>
        </section>
        <section aria-labelledby="icon-style" className="mt-6">
          <h2 id="icon-style" className="mb-1 font-medium">
            {t("config.iconStyle", { defaultValue: lang === "en" ? "Application icons" : "Icônes des applications" })}
          </h2>
          <p className="mb-2 text-sm text-muted">
            {lang === "en"
              ? "Look of the application icons for every user. Only a super administrator can change it."
              : "Apparence des icônes des applications pour tous les utilisateurs. Seul un super administrateur peut la changer."}
          </p>
          <IconStylePicker lang={lang} canEdit={canEditIcons} />
        </section>
        <section aria-labelledby="ai-settings" className="mt-6">
          <h2 id="ai-settings" className="mb-2 font-medium">
            {t("config.ai", { defaultValue: "Intelligence artificielle" })}
          </h2>
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {AI_SETTINGS.map((s) => (
              <li key={s.key}>
                <Link href={s.href} className="card flex items-center gap-3 p-4 hover:border-brand">
                  <span className="flex-1 font-medium">{lang === "en" ? s.en : s.fr}</span>
                  <Settings2 className="size-4 text-muted" aria-hidden />
                </Link>
              </li>
            ))}
          </ul>
        </section>
        <p className="mt-4 text-sm">
          <Link href="/documents" className="text-brand hover:underline">
            {t("documents.settingsLink")}
          </Link>
          {" · "}
          <Link href="/imports" className="text-brand hover:underline">
            {t("imports.settingsLink")}
          </Link>
          {" · "}
          <Link href="/settings/webhooks" className="text-brand hover:underline">
            {t("webhooks.settingsLink")}
          </Link>
          {" · "}
          <Link href="/settings/stockage" className="text-brand hover:underline">
            {lang === "en" ? "Storage spaces" : "Espaces de stockage"}
          </Link>
        </p>
      </div>
    </>
  );
}
