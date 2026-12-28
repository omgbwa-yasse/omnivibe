"use server";

import { request } from "@/lib/api";

export type Cell = { widget: string; indicator: string; title: string; x: number; y: number; w: number; h: number };

export async function saveLayout(id: string, layout: Cell[]) {
  return request<{ layout: Cell[] }>("POST", `/dashboards_studio/boards/${encodeURIComponent(id)}/layout`, { layout });
}
