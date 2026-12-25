import type { Metadata } from "next";
import Link from "next/link";

import { Badge } from "@/components/badge";
import { DialogSlot } from "@/components/dialog-slot";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { studioModule, studioModules, type StudioModuleRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ArchiveFieldButton, FieldForm, ObjectForm, PackageForm, RuleForm } from "./designer";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("studio.title") };
}

/** Designer of one Studio module: objects, fields, rules, packages. */
export default async function StudioModulePage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const { t } = await getT();
  let entityId: number;
  let mod: StudioModuleRow;
  let natives: { path: string; label: string }[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const [m, list] = await Promise.all([studioModule(entity.id, code), studioModules(entity.id)]);
    mod = m;
    natives = list.native_objects;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("studio.title"), href: "/studio" }, { label: mod.name }]} />
      <div className="grid gap-4 p-4">
        {!mod.editable && <p className="card p-3 text-sm">{t("studio.readOnlyModule")}</p>}
        {(mod.objects ?? []).map((o) => (
          <section key={o.id} className="card p-4" aria-labelledby={`obj-${o.code}`}>
            <h2 id={`obj-${o.code}`} className="mb-2 flex flex-wrap items-center gap-2 text-lg font-semibold">
              {o.name}
              <code className="text-xs text-muted">{o.code}</code>
              {o.extends && <Badge tone="info">{t("studio.extendsBadge", { target: o.extends })}</Badge>}
              <Link
                href={`/studio/apps/${mod.code}/${o.code}`}
                className="ms-auto text-sm font-normal text-brand hover:underline"
              >
                {t("studio.openApp")}
              </Link>
            </h2>
            <ul className="mb-3 divide-y divide-line text-sm">
              {o.fields.map((f) => (
                <li
                  key={f.id}
                  className={`flex flex-wrap items-center gap-2 py-1.5 ${f.is_archived ? "opacity-50" : ""}`}
                >
                  <span className="font-medium">{f.label}</span>
                  <code className="text-xs text-muted">{f.code}</code>
                  <Badge>{t(`studio.types.${f.type}`)}</Badge>
                  {f.required && <Badge tone="warning">{t("studio.required")}</Badge>}
                  {f.is_personal && <Badge tone="danger">{t("studio.personal")}</Badge>}
                  {f.formula && <code className="text-xs">= {f.formula}</code>}
                  {f.target && <code className="text-xs">→ {f.target}</code>}
                  {mod.editable && !f.is_archived && (
                    <span className="ms-auto">
                      <ArchiveFieldButton entityId={entityId} module={mod.code} obj={o.code} fieldId={f.id} />
                    </span>
                  )}
                </li>
              ))}
            </ul>
            {mod.editable && <FieldForm entityId={entityId} module={mod} obj={o} natives={natives} />}
            {o.rules.length > 0 && (
              <ul className="mt-3 text-sm">
                {o.rules.map((r) => (
                  <li key={r.id}>
                    <span className="font-medium">{r.name}</span> — {t(`studio.triggers.${r.trigger}`)}
                    {r.condition && <code className="ms-1 text-xs">si {r.condition}</code>}
                  </li>
                ))}
              </ul>
            )}
            {mod.editable && (
              <div className="mt-3">
                <DialogSlot label={t("studio.addRule")} tone="secondary">
                  <div className="mt-2">
                    <RuleForm entityId={entityId} module={mod.code} obj={o} />
                  </div>
                </DialogSlot>
              </div>
            )}
          </section>
        ))}
        {mod.editable && (
          <section className="card p-4" aria-labelledby="new-obj">
            <h2 id="new-obj" className="mb-2 text-lg font-semibold">
              {t("studio.newObject")}
            </h2>
            <p className="mb-2 text-sm text-muted">{t("studio.extendsHelp")}</p>
            <ObjectForm entityId={entityId} module={mod.code} natives={natives} />
          </section>
        )}
        {mod.origin === "local" && (
          <section className="card p-4" aria-labelledby="pkg">
            <h2 id="pkg" className="mb-2 text-lg font-semibold">
              {t("studio.publication")}
            </h2>
            <p className="mb-2 text-sm text-muted">{t("studio.publicationHelp")}</p>
            <PackageForm entityId={entityId} module={mod} />
          </section>
        )}
      </div>
    </>
  );
}
