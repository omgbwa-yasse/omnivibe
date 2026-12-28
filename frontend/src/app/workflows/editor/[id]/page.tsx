import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";

import { loadGraph, type Graph } from "./actions";
import { Canvas } from "./canvas";

export const metadata: Metadata = { title: "Éditeur de circuit" };

/** Add-on workflows_visual_editor. */
export default async function EditorPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let graph: Graph;
  try {
    graph = await loadGraph(Number(id));
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Workflows", href: "/apps/workflows" },
          { label: "Circuits", href: "/apps/workflows/definitions" },
          { label: graph.name, href: `/apps/workflows/definitions/${graph.id}` },
          { label: "Éditeur" },
        ]}
      >
        <a href={`/workflows/editor/${graph.id}/bpmn`} className="btn-secondary">
          Export BPMN
        </a>
      </ControlPanel>
      <div className="p-4">
        <Canvas initial={graph} />
      </div>
    </>
  );
}
