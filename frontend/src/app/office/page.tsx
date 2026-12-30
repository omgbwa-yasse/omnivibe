import type { Metadata } from "next";
import { cookies } from "next/headers";

import { displayOf } from "@/components/office/display";
import { OfficeHome } from "@/components/office/home";
import { NotesBoard } from "@/components/office/notes-board";
import type { Home } from "@/components/office/types";
import { ApiErrorState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { currentEntity, NoEntity } from "@/lib/entity";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Office" : "Bureau" };
}

const VIEWS = ["notes", "files", "shared", "recent", "starred", "trash"];

/** Module 147: the person's documents. */
export default async function OfficePage({
  searchParams,
}: {
  searchParams: Promise<{ view?: string; folder?: string; box?: string }>;
}) {
  const { view, folder, box } = await searchParams;
  const boxed = box === "away" || box === "reminders" ? box : "notes";
  let home: Home;
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const p = new URLSearchParams({ entity: String(entity.id), view: VIEWS.includes(view ?? "") ? view! : "files" });
    if (view === "notes") p.set("box", boxed);
    if (folder && /^\d+$/.test(folder)) p.set("folder", folder);
    home = await request<Home>("GET", `/office/home?${p}`);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? "No entity" : error} />;
  }
  if (home.view === "notes") return <NotesBoard initial={home} entity={entityId} box={boxed} />;
  const display = displayOf((await cookies()).get("omni_office_display")?.value);
  return <OfficeHome initial={home} entity={entityId} display={display} />;
}
