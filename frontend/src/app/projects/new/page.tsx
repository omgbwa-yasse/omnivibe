import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Unit, allRows, entityMembers, request, type EntityRow, type Me, type Member, type UnitRow } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { ProjectForm } from "../project-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("projects.new") };
}

/** A01 — create a draft project. */
export default async function NewProjectPage() {
  const { t } = await getT();
  let entity: EntityRow | null;
  let members: Member[] = [];
  let units: UnitRow[] = [];
  let me: Me | null = null;
  try {
    entity = await currentEntity();
    if (entity) {
      [members, units, me] = await Promise.all([
        entityMembers(entity.id),
        allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")),
        request<Me>("GET", "/auth/me"),
      ]);
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!entity) return <ApiErrorState error={t("errors.noEntity")} />;

  return (
    <>
      <ControlPanel crumbs={[{ label: t("projects.title"), href: "/projects" }, { label: t("common.new") }]} />
      <div className="p-4">
        <ProjectForm
          entityId={entity.id}
          members={members}
          units={units}
          defaultManagerId={me?.id}
          defaultCurrency={entity.currency}
        />
      </div>
    </>
  );
}
