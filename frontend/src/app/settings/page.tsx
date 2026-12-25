import type { Metadata } from "next";
import Link from "next/link";
import { Settings2 } from "lucide-react";

import { AI_SETTINGS } from "@/components/ai-tabs";
import { ModuleIcon } from "@/components/module-icon";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { listModules, type ModuleRow } from "@/lib/api";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("config.title") };
}

/** Entry point of module configuration: one card per loaded business module. */
export default async function SettingsIndex() {
  const { t, locale: lang } = await getT();
  let modules: ModuleRow[];
  try {
    modules = (await listModules()).filter((m) => m.kind === "module");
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
