import { notFound } from "next/navigation";
import { Building2 } from "lucide-react";

import { ModuleIcon } from "@/components/module-icon";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { getEntity, modulesFor, request, type EntityRow, type Me, type ModuleRow } from "@/lib/api";

import { ModulesForm } from "./modules-form";

/** Record page template: sheet centered, max 1140 px (design.md §7). */
export default async function EntityPage({ params }: { params: Promise<{ id: string }> }) {
  const id = Number((await params).id);
  if (!Number.isInteger(id)) notFound();
  const { t } = await getT();

  let entity: EntityRow | null;
  let me: Me;
  let modules: ModuleRow[];
  try {
    [entity, me, modules] = await Promise.all([getEntity(id), request<Me>("GET", "/auth/me"), modulesFor(id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!entity) notFound();

  return (
    <>
      <ControlPanel crumbs={[{ label: t("entities.title"), href: "/entities" }, { label: entity.name }]} />
      <div className="p-4">
        <article className="card p-6">
          <header className="mb-6 flex items-center gap-3">
            <span className="grid size-12 place-items-center rounded-xl bg-brand-subtle text-brand">
              <Building2 className="size-6" aria-hidden />
            </span>
            <div>
              <h1 className="text-2xl font-medium">{entity.name}</h1>
              <p className="text-muted">{entity.organisation_name}</p>
            </div>
          </header>
          <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
            <Field label={t("entities.col.country")}>
              <Badge>{entity.country}</Badge>
            </Field>
            <Field label={t("entities.col.currency")}>
              <span className="font-mono">{entity.currency}</span>
            </Field>
            <Field label={t("entities.col.pack")}>
              {entity.country_pack ? (
                <Badge tone="success">{entity.country_pack}</Badge>
              ) : (
                <span className="text-muted">{t("common.none")}</span>
              )}
            </Field>
          </dl>
          <h2 className="mt-8 mb-3 text-lg font-medium">{t("entities.modules")}</h2>
          {me.is_superuser ? (
            <ModulesForm
              entityId={entity.id}
              modules={modules.filter((m) => m.kind !== "core")}
              allOn={entity.enabled_modules.length === 0}
            />
          ) : entity.enabled_modules.length ? (
            <ul className="flex flex-wrap gap-2">
              {entity.enabled_modules.map((m) => (
                <li key={m} className="flex items-center gap-1.5 rounded-md border border-line px-2 py-1 text-sm">
                  <ModuleIcon name={m} className="size-4 text-muted" /> {m}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-muted">{t("entities.allModules")}</p>
          )}
        </article>
      </div>
    </>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline gap-3 border-b border-line py-2">
      <dt className="w-32 shrink-0 text-sm text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}
