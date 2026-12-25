import { notFound, redirect } from "next/navigation";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Task, findRow, type TaskRow } from "@/lib/api";

import { TaskForm } from "../../new/task-form";

/** A04 — Edit title, description, priority, due date. */
export default async function EditTaskPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t } = await getT();
  let task: TaskRow | null;
  try {
    task = await findRow<TaskRow>(Task, id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!task) notFound();
  if (!task.allowed_actions?.includes("update")) redirect(`/tasks/${task.id}`);
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("tasks.title"), href: "/tasks" },
          { label: task.title, href: `/tasks/${task.id}` },
          { label: t("tasks.edit.action") },
        ]}
      />
      <div className="p-4">
        <TaskForm entityId={task.entity_id} members={[]} units={[]} task={task} />
      </div>
    </>
  );
}
