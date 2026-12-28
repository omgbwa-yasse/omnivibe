import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { KanbanBoard, type Column } from "./board";

export const metadata: Metadata = { title: "Tableau Kanban" };

export default async function KanbanPage({ searchParams }: { searchParams: Promise<{ mine?: string }> }) {
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error="Choisissez une entité." />;
  const { mine } = await searchParams;
  let columns: Column[];
  try {
    columns = (await request<{ columns: Column[] }>("GET", `tasks_kanban_dnd/board?entity=${entity.id}${mine ? "&mine=1" : ""}`)).columns;
  } catch (e) {
    return <ApiErrorState error={e} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Tâches", href: "/tasks" }, { label: "Tableau Kanban" }]}
        actions={
          <Link href={mine ? "/tasks/kanban" : "/tasks/kanban?mine=1"} className="btn-secondary">
            {mine ? "Toutes les tâches" : "Mes tâches"}
          </Link>
        }
      />
      <div className="p-4">
        <p className="mb-3 text-sm text-muted">Glissez une carte d&apos;une colonne à l&apos;autre pour changer son statut, ou dans la colonne pour la reclasser.</p>
        <KanbanBoard initial={columns} />
      </div>
    </>
  );
}
