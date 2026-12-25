import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  Task,
  Unit,
  allRows,
  entityMembers,
  findRow,
  request,
  type EntityRow,
  type Me,
  type Member,
  type TaskRow,
  type UnitRow,
} from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { TaskForm } from "./task-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("tasks.new") };
}

/** A01 (create) and A02 (subtask, with ?parent=<id>). */
export default async function NewTaskPage({ searchParams }: { searchParams: Promise<{ parent?: string }> }) {
  const { parent: parentId } = await searchParams;
  const { t } = await getT();
  let entity: EntityRow | null;
  let members: Member[] = [];
  let units: UnitRow[] = [];
  let parent: TaskRow | null = null;
  let me: Me | null = null;
  try {
    entity = await currentEntity();
    if (entity) {
      [members, units, parent, me] = await Promise.all([
        entityMembers(entity.id),
        allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")),
        parentId ? findRow<TaskRow>(Task, parentId) : Promise.resolve(null),
        request<Me>("GET", "/auth/me"),
      ]);
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!entity) return <ApiErrorState error={t("errors.noEntity")} />;

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("tasks.title"), href: "/tasks" },
          ...(parent ? [{ label: parent.title, href: `/tasks/${parent.id}` }] : []),
          { label: t("common.new") },
        ]}
      />
      <div className="p-4">
        <TaskForm entityId={entity.id} members={members} units={units} parent={parent} defaultAssignee={me?.id} />
      </div>
    </>
  );
}
