import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Unit, allRows, entityMembers, type UnitRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { fieldRefs, type FieldRefs } from "@/lib/field";

import { TechnicianForm, TypeForm } from "../forms";
import { FieldTabs } from "../tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("field.tabs.technicians") };
}

/** F02, F03 — technicians with their skills, and the intervention types. */
export default async function TechniciansPage() {
  const { t } = await getT();
  let refs: FieldRefs;
  let entityId = 0;
  let members: { value: number; label: string }[] = [];
  let units: { value: number; label: string }[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await fieldRefs(entity.id);
    if (refs.rights.manage) {
      const [m, u] = await Promise.all([
        entityMembers(entity.id).catch(() => []),
        allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")).catch(() => []),
      ]);
      const known = new Set(refs.technicians.map((x) => x.user_id));
      members = m.filter((x) => !known.has(x.id)).map((x) => ({ value: x.id, label: x.name }));
      units = u.map((x) => ({ value: x.id, label: x.name }));
    }
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const manage = refs.rights.manage;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("field.title"), href: "/field" }, { label: t("field.tabs.technicians") }]} />
      <FieldTabs current="technicians" />
      <div className="flex justify-end px-4 pt-4">
        {manage && (
          <DialogSlot label={t("field.tech.new")}>
            <TechnicianForm entityId={entityId} members={members} units={units} />
          </DialogSlot>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-4">
          {refs.technicians.length === 0 ? (
            <div className="card">
              <EmptyState title={t("field.noTechnician")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {refs.technicians.map((x) => (
                <li key={x.id} className="px-4 py-3">
                  <details>
                    <summary className="flex cursor-pointer items-center gap-2">
                      <span aria-hidden className="size-3 rounded-full" style={{ background: x.color }} />
                      <span className="font-medium">{x.name}</span>
                      {x.unit_name && <span className="text-sm text-muted">{x.unit_name}</span>}
                      {x.skills.map((s) => (
                        <Badge key={s} tone="info">
                          {s}
                        </Badge>
                      ))}
                      {!x.is_active && <Badge tone="neutral">{t("field.tech.inactive")}</Badge>}
                    </summary>
                    {manage && (
                      <div className="mt-3 max-w-md">
                        <TechnicianForm entityId={entityId} members={[]} units={units} tech={x} />
                      </div>
                    )}
                  </details>
                </li>
              ))}
            </ul>
          )}
          <section className="card">
            <header className="flex items-center gap-3 border-b border-line px-4 py-3">
              <h2 className="font-medium">{t("field.types")}</h2>
              {manage && (
                <span className="ml-auto">
                  <DialogSlot label={t("field.typeForm.new")}>
                    <TypeForm entityId={entityId} />
                  </DialogSlot>
                </span>
              )}
            </header>
            <ul className="divide-y divide-line">
              {refs.types.map((x) => (
                <li key={x.id} className="flex flex-wrap items-center gap-2 px-4 py-2 text-sm">
                  <span className="font-mono">{x.prefix}</span>
                  <span className="font-medium">{x.label}</span>
                  <span className="text-muted">
                    {x.duration_minutes ? `${x.duration_minutes} min` : ""}
                    {x.skill && ` · ${x.skill}`}
                    {` · ${t("field.checkPoints", { count: x.checklist.length })}`}
                  </span>
                  {x.requires_signature && <Badge tone="brand">{t("field.form.signature")}</Badge>}
                  {!x.is_active && <Badge tone="neutral">{t("field.tech.inactive")}</Badge>}
                  {manage && (
                    <span className="ml-auto">
                      <DialogSlot label={t("field.typeForm.edit")} tone="secondary" icon={false}>
                        <TypeForm entityId={entityId} type={x} />
                      </DialogSlot>
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </>
  );
}
