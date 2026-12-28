"use server";

import { request } from "@/lib/api";

export type Step = { id: number; key: string; name: string; kind: string; assignment: string; order: number };
export type Transition = { id: number; source: number; target: number | null; outcome: string; name: string; is_default: boolean };
export type Graph = {
  id: number;
  name: string;
  status: string;
  version: number;
  editable: boolean;
  steps: Step[];
  transitions: Transition[];
  positions: Record<string, { x: number; y: number }>;
};

type Done = { ok: true } | { ok: false; message: string };

function fail(e: unknown): Done {
  const errors = (e as { errors?: Record<string, string[]> }).errors;
  const first = errors ? Object.values(errors).flat()[0] : undefined;
  return { ok: false, message: first ?? (e instanceof Error ? e.message : "Opération refusée") };
}

export async function loadGraph(id: number) {
  return request<Graph>("GET", `/workflows_visual_editor/definitions/${id}/graph`);
}

export async function savePositions(id: number, positions: Graph["positions"]) {
  return request<Graph>("POST", `/workflows_visual_editor/definitions/${id}/graph`, { positions });
}

/** Steps and transitions go through module 16's own endpoints and checks. */
export async function addStep(definition: number, name: string, kind: string, order: number): Promise<Done> {
  const key =
    name
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "")
      .slice(0, 30) || `etape-${order}`;
  try {
    await request("POST", "/workflows/steps", {
      definition_id: definition,
      key: `${key}-${order}`,
      name,
      kind,
      order,
      assignment: "requester",
    });
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}

export async function removeStep(id: number): Promise<Done> {
  try {
    await request("DELETE", `/workflows/steps/${id}`);
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}

export async function addTransition(definition: number, source: number, target: number | null, outcome: string): Promise<Done> {
  try {
    await request("POST", "/workflows/transitions", { definition_id: definition, source_id: source, target_id: target, outcome });
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}

export async function removeTransition(id: number): Promise<Done> {
  try {
    await request("DELETE", `/workflows/transitions/${id}`);
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}
