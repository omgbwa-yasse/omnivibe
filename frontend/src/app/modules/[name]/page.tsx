import Link from "next/link";
import { CircleCheck, CircleX } from "lucide-react";

import { ModuleIcon } from "@/components/module-icon";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { moduleSheet, type ModuleBrief, type ModuleSheet } from "@/lib/core";
import { currentEntity } from "@/lib/entity";

/** Module 3 — module sheet: dependencies, dependents, add-ons, rights, events, settings, configuration state. */
export default async function ModulePage({ params }: { params: Promise<{ name: string }> }) {
  const { name } = await params;
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  let m: ModuleSheet;
  try {
    m = await moduleSheet(name, entity?.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }

  const list = (rows: ModuleBrief[]) =>
    rows.length === 0 ? (
      <p className="text-muted">{t("common.none")}</p>
    ) : (
      <ul className="flex flex-wrap gap-2">
        {rows.map((r) => (
          <li key={r.name}>
            <Link
              href={`/modules/${r.name}`}
              className="flex items-center gap-1.5 rounded-md border border-line px-2 py-1 text-sm hover:bg-gray-50 dark:hover:bg-gray-800"
            >
              <ModuleIcon name={r.name} className="size-4 text-muted" /> {r.label || r.name}
              {r.enabled === false && <Badge tone="warning">{t("registry.off")}</Badge>}
              {!r.loaded && <Badge>{t("registry.notLoaded")}</Badge>}
            </Link>
          </li>
        ))}
      </ul>
    );

  return (
    <>
      <ControlPanel crumbs={[{ label: t("modules.title"), href: "/modules" }, { label: m.label || m.name }]} />
      <div className="p-4">
        <article className="card flex flex-col gap-6 p-6">
          <header className="flex flex-wrap items-center gap-3">
            <ModuleIcon name={m.name} className="size-8 text-brand" />
            <h1 className="text-2xl font-medium">
              {m.number ? `${m.number} · ` : ""}
              {m.label}
            </h1>
            <code className="font-mono text-muted">{m.name}</code>
            <Badge tone="brand">{t(`modules.kind.${m.kind}`, { defaultValue: m.kind })}</Badge>
            <span className="text-sm text-muted">v{m.version}</span>
            {m.enabled !== null && (
              <Badge tone={m.enabled ? "success" : "warning"}>{m.enabled ? t("registry.on") : t("registry.off")}</Badge>
            )}
            {m.configured !== null && (
              <Badge tone={m.configured ? "success" : "danger"}>
                {m.configured ? t("registry.configured") : t("registry.notConfigured")}
              </Badge>
            )}
          </header>
          {entity && m.can_manage && m.kind !== "core" && (
            <p className="text-sm">
              <Link href={`/entities/${entity.id}`} className="text-brand hover:underline">
                {t("registry.manageForEntity", { entity: entity.name })}
              </Link>
            </p>
          )}

          <section>
            <h2 className="mb-2 text-lg font-medium">{t("registry.requires")}</h2>
            {list(m.requires)}
          </section>
          <section>
            <h2 className="mb-2 text-lg font-medium">{t("registry.dependents")}</h2>
            {list(m.dependents)}
          </section>
          <section>
            <h2 className="mb-2 text-lg font-medium">{t("registry.addons")}</h2>
            {list(m.addons)}
          </section>

          {m.checks.length > 0 && (
            <section>
              <h2 className="mb-2 text-lg font-medium">{t("registry.checks")}</h2>
              <ul className="flex flex-col gap-1">
                {m.checks.map((c) => (
                  <li key={c.code} className="flex items-center gap-2 text-sm">
                    {c.ok ? (
                      <CircleCheck className="size-4 text-success" aria-label="OK" />
                    ) : (
                      <CircleX className="size-4 text-danger" aria-label="KO" />
                    )}
                    <span className="font-mono text-muted">{c.code}</span> {c.label}
                    {!c.ok && c.fix && (
                      <Link href={c.fix} className="text-brand hover:underline">
                        {c.message}
                      </Link>
                    )}
                    {c.blocking && <Badge>{t("registry.blocking")}</Badge>}
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section>
            <h2 className="mb-2 text-lg font-medium">{t("registry.permissions")}</h2>
            {m.permissions.length === 0 ? (
              <p className="text-muted">{t("common.none")}</p>
            ) : (
              <ul className="flex flex-col gap-1 text-sm">
                {m.permissions.map((p) => (
                  <li key={p.permission}>
                    <code className="font-mono">{p.permission}</code>
                    {p.description && <span className="text-muted"> — {p.description}</span>}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="grid gap-6 sm:grid-cols-2">
            <div>
              <h2 className="mb-2 text-lg font-medium">{t("registry.emits")}</h2>
              <p className="font-mono text-sm">{m.events.emits.join(", ") || "—"}</p>
            </div>
            <div>
              <h2 className="mb-2 text-lg font-medium">{t("registry.consumes")}</h2>
              <p className="font-mono text-sm">{m.events.consumes.join(", ") || "—"}</p>
            </div>
          </section>

          {m.settings.length > 0 && (
            <section>
              <h2 className="mb-2 text-lg font-medium">{t("registry.settings")}</h2>
              <ul className="flex flex-col gap-1 text-sm">
                {m.settings.map((s) => (
                  <li key={s.key}>
                    <span className="font-mono text-muted">{s.code}</span> {s.label || s.key}
                  </li>
                ))}
              </ul>
              <Link href={`/settings/${m.name}`} className="mt-2 inline-block text-sm text-brand hover:underline">
                {t("registry.openSettings")}
              </Link>
            </section>
          )}

          {m.scheduled_tasks.length > 0 && (
            <section>
              <h2 className="mb-2 text-lg font-medium">{t("registry.tasks")}</h2>
              <ul className="font-mono text-sm">
                {m.scheduled_tasks.map((s) => (
                  <li key={s.name}>
                    {s.name} <span className="text-muted">{s.schedule}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </article>
      </div>
    </>
  );
}
