import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { type Column, PipelineBoard, type Reason } from "./board";

export const metadata: Metadata = { title: "Pipeline" };

type Board = {
  pipelines: { id: number; name: string; is_default: boolean }[];
  pipeline: { id: number; name: string } | null;
  stages: Column[];
  can_move: boolean;
  can_close: boolean;
  lost_reasons: Reason[];
};

/** F07 — pipeline board of module 142: opportunities by stage, drag and drop. */
export default async function PipelinePage({ searchParams }: { searchParams: Promise<{ pipeline?: string }> }) {
  const { pipeline } = await searchParams;
  let board: Board;
  let currency = "XAF";
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    currency = entity.currency;
    const qs = new URLSearchParams({ entity: String(entity.id), ...(pipeline ? { pipeline } : {}) });
    board = await request<Board>("GET", `/crm/board?${qs}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "CRM", href: "/apps/crm" },
          { label: board.pipeline?.name ?? "Pipeline" },
        ]}
      />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="mr-4 text-xl font-semibold">Pipeline</h1>
          {board.pipelines.map((p) => (
            <Link
              key={p.id}
              href={`/crm/pipeline?pipeline=${p.id}`}
              aria-current={p.id === board.pipeline?.id ? "page" : undefined}
              className={p.id === board.pipeline?.id ? "btn-primary" : "btn-secondary"}
            >
              {p.name}
            </Link>
          ))}
          <Link href="/apps/crm/opportunities" className="btn-secondary ml-auto">
            Liste des opportunités
          </Link>
          <Link href="/crm/reports" className="btn-secondary">
            Entonnoir et prévisions
          </Link>
        </div>
        {board.pipeline ? (
          <PipelineBoard
            stages={board.stages}
            canMove={board.can_move}
            canClose={board.can_close}
            reasons={board.lost_reasons}
            currency={currency}
          />
        ) : (
          <p className="text-muted">
            Aucun pipeline. <Link href="/apps/crm/pipelines">Créez-en un</Link>.
          </p>
        )}
      </div>
    </>
  );
}
