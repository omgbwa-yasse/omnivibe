import type { Metadata } from "next";

import { AiTabs, aiSettingsCrumbs } from "@/components/ai-tabs";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { aiAdmin, aiUsage, type AiAdmin } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ProfileForm, ProviderActions, ProviderForm } from "./forms";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ai.admin.title") };
}

/** Module 8 administration: providers (local or proprietary), models, usage profiles, tools, usage. */
export default async function AiSettingsPage() {
  const { t, intl, locale } = await getT();
  let entityId: number;
  let data: AiAdmin;
  let usage: Awaited<ReturnType<typeof aiUsage>> | null;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [data, usage] = await Promise.all([aiAdmin(entity.id), aiUsage(entity.id).catch(() => null)]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const models = data.providers.flatMap((p) =>
    p.models
      .filter((m) => m.is_active)
      .map((m) => ({ value: m.id, label: `${m.label || m.model_id} · ${p.name}${p.is_local ? "" : " ↗"}` })),
  );
  const num = new Intl.NumberFormat(intl);
  return (
    <>
      <ControlPanel crumbs={aiSettingsCrumbs(locale, t("ai.admin.title"), t("config.title"))} />
      <AiTabs current="providers" lang={locale} />
      <div className="grid gap-4 p-4">
        <section className="card p-4" aria-labelledby="ai-prov">
          <h2 id="ai-prov" className="mb-1 text-lg font-semibold">
            {t("ai.admin.providers")}
          </h2>
          <p className="mb-3 text-sm text-muted">{t("ai.admin.providersHelp")}</p>
          <ul className="mb-4 flex flex-col gap-4">
            {data.providers.map((p) => (
              <li key={p.id} className="rounded-md border border-line p-3">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <span className="font-semibold">{p.name}</span>
                  <Badge tone={p.is_local ? "success" : "info"}>
                    {p.is_local ? t("ai.admin.local") : t("ai.admin.external")}
                  </Badge>
                  <Badge tone={p.last_check_ok ? "success" : "warning"}>
                    {p.last_check_ok ? t("ai.admin.ok") : t("ai.admin.untested")}
                  </Badge>
                  <code className="w-full text-xs text-muted">
                    {p.driver} · {p.base_url}
                  </code>
                  {p.models.length > 0 && (
                    <span className="w-full text-xs">{p.models.map((m) => m.label || m.model_id).join(", ")}</span>
                  )}
                </div>
                <ProviderActions provider={p} />
              </li>
            ))}
          </ul>
          <h3 className="mb-2 font-medium">{t("ai.admin.addProvider")}</h3>
          <ProviderForm entityId={entityId} drivers={data.drivers} />
        </section>
        <section className="card p-4" aria-labelledby="ai-prof">
          <h2 id="ai-prof" className="mb-3 text-lg font-semibold">
            {t("ai.admin.profiles")}
          </h2>
          <div className="flex flex-col gap-3">
            {data.profiles.map((p) => (
              <ProfileForm key={p.code} entityId={entityId} profile={p} models={models} />
            ))}
          </div>
        </section>
        <section className="card p-4" aria-labelledby="ai-tools">
          <h2 id="ai-tools" className="mb-3 text-lg font-semibold">
            {t("ai.admin.toolsTitle")}
          </h2>
          <ul className="grid gap-1 text-sm sm:grid-cols-2">
            {data.tools.map((tool) => (
              <li key={tool.name}>
                <code className="text-xs">{tool.name}</code>{" "}
                <Badge tone={tool.access === "read" ? "neutral" : "warning"}>{t(`ai.access.${tool.access}`)}</Badge>
                <span className="block text-muted">{tool.description}</span>
              </li>
            ))}
          </ul>
        </section>
        {usage && (
          <section className="card p-4" aria-labelledby="ai-usage">
            <h2 id="ai-usage" className="mb-2 text-lg font-semibold">
              {t("ai.admin.usage", { calls: num.format(usage.calls), errors: num.format(usage.errors) })}
            </h2>
            <table className="w-full text-sm">
              <tbody className="divide-y divide-line">
                {usage.by_model.map((r) => (
                  <tr key={r.model__model_id ?? "none"}>
                    <td className="py-1">{r.model__label || r.model__model_id}</td>
                    <td className="py-1 text-end tabular-nums">
                      {num.format(r.input + r.output)} {t("ai.admin.tokens")}
                    </td>
                    <td className="py-1 text-end tabular-nums">
                      {r.cost} {r.currency}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
      </div>
    </>
  );
}
