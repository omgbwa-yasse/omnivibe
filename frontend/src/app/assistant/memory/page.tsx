import type { Metadata } from "next";
import Link from "next/link";
import { DialogSlot } from "@/components/dialog-slot";
import { Trash2 } from "lucide-react";

import { AiTabs, aiTitle } from "@/components/ai-tabs";
import { ConfirmButton } from "@/components/confirm-button";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { forgetMemory } from "./actions";
import { MemoryForm } from "./form";

type Memory = {
  id: number;
  kind: string;
  category: string;
  title: string;
  keywords: string;
  content: string;
  conversation_id: number | null;
  uses: number;
  updated_at: string;
};

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).locale === "en" ? "My memory" : "Ma mémoire" };
}

/** Module 8 v0.2 — the person's own memory, by category: what the AI keeps between conversations (RG10–RG14). */
export default async function MemoryPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string; category?: string }>;
}) {
  const sp = await searchParams;
  const { locale, intl } = await getT();
  const en = locale === "en";
  let entityId: number;
  let rows: Memory[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const qs = new URLSearchParams({ entity: String(entity.id) });
    if (sp.q) qs.set("q", sp.q);
    if (sp.category) qs.set("category", sp.category);
    rows = (await request<{ data: Memory[] }>("GET", `/ai/memories?${qs}`)).data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? "No entity" : error} />;
  }
  const groups = new Map<string, Memory[]>();
  for (const m of rows) groups.set(m.category || "-", [...(groups.get(m.category || "-") ?? []), m]);
  const date = new Intl.DateTimeFormat(intl, { dateStyle: "medium" });
  return (
    <>
      <ControlPanel
        crumbs={[{ label: aiTitle(locale), href: "/assistant" }, { label: en ? "My memory" : "Ma mémoire" }]}
      />
      <AiTabs current="memory" lang={locale} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_360px]">
        <section className="space-y-4">
          <p className="text-sm text-muted">
            {en
              ? "Only you see this memory. The AI receives only the list of categories with each question, then looks up the titles and reads what it needs."
              : "Vous seul voyez cette mémoire. À chaque question, l'IA ne reçoit que la liste des catégories, puis consulte les titres et ne lit que ce dont elle a besoin."}
          </p>
          <form className="flex gap-2" role="search">
            <input
              name="q"
              defaultValue={sp.q}
              className="input flex-1"
              aria-label={en ? "Search" : "Rechercher"}
              placeholder={en ? "Search my memory…" : "Rechercher dans ma mémoire…"}
            />
            <button className="btn-secondary">{en ? "Search" : "Rechercher"}</button>
          </form>
          {rows.length === 0 && (
            <EmptyState title={en ? "Nothing remembered yet" : "Rien de mémorisé pour l'instant"} />
          )}
          {[...groups].map(([category, items]) => (
            <div key={category} className="card p-3">
              <h2 className="mb-2 text-sm font-semibold">
                <Link href={`/assistant/memory?category=${encodeURIComponent(category)}`}>{category}</Link>{" "}
                <span className="font-normal text-muted">({items.length})</span>
              </h2>
              <ul className="divide-y divide-line text-sm">
                {items.map((m) => (
                  <li key={m.id} className="flex items-start gap-3 py-2">
                    <div className="flex-1">
                      <p className="font-medium">{m.title}</p>
                      <p className="whitespace-pre-wrap text-muted">{m.content}</p>
                      <p className="mt-1 text-xs text-muted">
                        {m.kind} · {date.format(new Date(m.updated_at))}
                        {m.conversation_id && (
                          <>
                            {" · "}
                            <Link href={`/assistant?c=${m.conversation_id}`} className="underline">
                              {en ? "conversation" : "conversation"}
                            </Link>
                          </>
                        )}
                      </p>
                    </div>
                    <form action={forgetMemory}>
                      <input type="hidden" name="memory" value={m.id} />
                      <ConfirmButton className="btn-secondary px-2" aria-label={en ? "Forget" : "Oublier"}>
                        <Trash2 className="size-4" aria-hidden />
                      </ConfirmButton>
                    </form>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>
        <aside className="h-fit">
          <DialogSlot label={en ? "Add to my memory" : "Ajouter à ma mémoire"} icon={false}>
            <MemoryForm entityId={entityId} lang={locale} />
          </DialogSlot>
        </aside>
      </div>
    </>
  );
}
