import type { Metadata } from "next";
import Link from "next/link";
import { Archive, CircleCheck, CircleX, Download, Hash, TriangleAlert } from "lucide-react";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { AI_SETTINGS_MODULE, AiTabs, aiSettingsCrumbs } from "@/components/ai-tabs";
import { getT } from "@/i18n/server";
import {
  configSequences,
  configSettings,
  configStatus,
  listModules,
  type ConfigSequence,
  type ConfigSetting,
  type ConfigStatus,
  type ModuleRow,
} from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ImportForm } from "./import-form";
import { SettingForm } from "./setting-form";

type Params = { params: Promise<{ module: string }> };

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("config.title") };
}

const SECTIONS = ["general", "numbering", "deadlines", "notifications", "printing", "integrations", "addons"];

/** Module configuration (omni-module-builder §9): parameters by section, checks, numbering, transport. */
export default async function ModuleSettingsPage({ params }: Params) {
  const { module } = await params;
  const { t, locale: lang } = await getT();
  let entityId = 0;
  let settings: ConfigSetting[];
  let status: ConfigStatus;
  let seqs: ConfigSequence[];
  let info: ModuleRow | undefined;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    let modules: ModuleRow[];
    [settings, status, seqs, modules] = await Promise.all([
      configSettings(module, entity.id),
      configStatus(module, entity.id),
      configSequences(module, entity.id),
      listModules(),
    ]);
    info = modules.find((m) => m.name === module);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const name = info ? t(`apps.${module}`, { defaultValue: info.label || module }) : module;
  const sections = [...new Set(settings.map((s) => s.section))].sort(
    (a, b) => ((SECTIONS.indexOf(a) + 99) % 99) - ((SECTIONS.indexOf(b) + 99) % 99),
  );

  return (
    <>
      <ControlPanel
        crumbs={
          AI_SETTINGS_MODULE[module]
            ? aiSettingsCrumbs(lang, name, t("config.title"))
            : [{ label: t("config.title"), href: "/settings" }, { label: name }]
        }
      />
      {AI_SETTINGS_MODULE[module] && <AiTabs current={AI_SETTINGS_MODULE[module]} lang={lang} />}
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_340px]">
        <div className="flex flex-col gap-4">
          <h1 className="text-xl font-medium">{t("config.moduleTitle", { name })}</h1>
          {settings.length === 0 && <EmptyState title={t("config.noSettings")} />}
          {sections.map((section) => (
            <section key={section} className="card px-4 py-2" aria-labelledby={`sec-${section}`}>
              <h2 id={`sec-${section}`} className="pt-2 font-medium">
                {t(`config.section.${section}`, { defaultValue: section })}
              </h2>
              {settings
                .filter((s) => s.section === section)
                .map((s) => (
                  <SettingForm key={s.key} module={module} entityId={entityId} s={s} />
                ))}
            </section>
          ))}
        </div>

        <aside className="flex flex-col gap-4">
          <section className="card p-4" aria-labelledby="checks">
            <h2 id="checks" className="mb-3 font-medium">
              {t("config.checks")}
            </h2>
            {status.checks.length === 0 ? (
              <p className="text-sm text-muted">{t("config.noChecks")}</p>
            ) : (
              <ul className="space-y-3 text-sm">
                {status.checks.map((c) => (
                  <li key={c.code} className="flex items-start gap-2">
                    {c.ok ? (
                      <CircleCheck
                        className="mt-0.5 size-4 shrink-0 text-success-text dark:text-green-300"
                        aria-label="OK"
                      />
                    ) : c.blocking ? (
                      <CircleX
                        className="mt-0.5 size-4 shrink-0 text-danger-text dark:text-red-300"
                        aria-label={t("config.blocking")}
                      />
                    ) : (
                      <TriangleAlert
                        className="mt-0.5 size-4 shrink-0 text-warning-text dark:text-amber-300"
                        aria-label={t("config.reminder")}
                      />
                    )}
                    <div>
                      <p>
                        <span className="font-mono text-xs text-muted">{c.code}</span> {c.label}
                      </p>
                      {!c.ok && (
                        <p className="text-xs text-muted">
                          {c.message}{" "}
                          {c.fix && (
                            <Link href={c.fix} className="text-brand hover:underline">
                              {t("config.fix")}
                            </Link>
                          )}
                        </p>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            )}
            <p
              className={`mt-3 text-sm ${status.complete ? "text-success-text dark:text-green-300" : "text-warning-text dark:text-amber-300"}`}
            >
              {t(status.complete ? "config.complete" : "config.incomplete")}
            </p>
          </section>

          {seqs.length > 0 && (
            <section className="card p-4" aria-labelledby="sequences">
              <h2 id="sequences" className="mb-3 flex items-center gap-2 font-medium">
                <Hash className="size-4" aria-hidden /> {t("config.sequences")}
              </h2>
              <dl className="space-y-2 text-sm">
                {seqs.map((q) => (
                  <div key={q.name}>
                    <dt className="text-muted">{t(`config.sequence.${module}.${q.name}`, { defaultValue: q.name })}</dt>
                    <dd>
                      {t("config.nextNumber")} <span className="font-mono font-medium">{q.next}</span>
                      <span className="block text-xs text-muted">{t(`config.reset_${q.reset}`)}</span>
                    </dd>
                  </div>
                ))}
              </dl>
            </section>
          )}

          <section className="card p-4" aria-labelledby="backup">
            <h2 id="backup" className="mb-1 flex items-center gap-2 font-medium">
              <Archive className="size-4" aria-hidden /> Sauvegarde
            </h2>
            <p className="mb-3 text-xs text-muted">
              Sauvegarder les données de cette application pour l&apos;entité en cours, ou importer une sauvegarde.
            </p>
            <Link href={`/settings/${module}/backup`} className="btn-secondary w-fit">
              Ouvrir la sauvegarde
            </Link>
          </section>

          <section className="card p-4" aria-labelledby="transport">
            <h2 id="transport" className="mb-1 font-medium">
              {t("config.transport")}
            </h2>
            <p className="mb-3 text-xs text-muted">{t("config.transportHint")}</p>
            <a href={`/settings/export?entity=${entityId}`} className="btn-secondary mb-4 w-fit">
              <Download className="size-4" aria-hidden /> {t("config.export")}
            </a>
            <ImportForm entityId={entityId} />
          </section>
        </aside>
      </div>
    </>
  );
}
