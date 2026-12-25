import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Project, Unit, allRows, entityMembers, findRow, type Member, type ProjectRow, type UnitRow } from "@/lib/api";

import { ProjectForm } from "../../project-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("projects.edit.title") };
}

/** A02 — edit an open project. */
export default async function EditProjectPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t } = await getT();
  let project: ProjectRow | null;
  let members: Member[] = [];
  let units: UnitRow[] = [];
  try {
    project = await findRow<ProjectRow>(Project, id);
    if (project) {
      [members, units] = await Promise.all([
        entityMembers(project.entity_id),
        allRows<UnitRow>(Unit.where("entity", "=", project.entity_id).orderBy("name", "asc")),
      ]);
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!project) notFound();

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("projects.title"), href: "/projects" },
          { label: project.code, href: `/projects/${project.id}` },
          { label: t("projects.edit.action") },
        ]}
      />
      <div className="p-4">
        <ProjectForm
          entityId={project.entity_id}
          members={members}
          units={units}
          project={project}
          defaultCurrency={project.currency}
        />
      </div>
    </>
  );
}
