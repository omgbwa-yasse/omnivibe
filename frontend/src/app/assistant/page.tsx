import type { Metadata } from "next";
import Link from "next/link";
import { Plus, Trash2 } from "lucide-react";

import { MobileFold } from "@/components/mobile-fold";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { aiConversation, aiConversations, type AiConversation } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { deleteConversation, newConversation } from "./actions";
import { Chat } from "./chat";
import { ConfirmButton } from "@/components/confirm-button";
import { AiTabs, aiTitle } from "@/components/ai-tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ai.title") };
}

/** Module 8 — the assistant: conversations on the left, the current thread on the right. */
export default async function AssistantPage({ searchParams }: { searchParams: Promise<{ c?: string }> }) {
  const sp = await searchParams;
  const { t, locale } = await getT();
  let entityId: number;
  let list: AiConversation[];
  let current: AiConversation | null = null;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    list = await aiConversations(entity.id);
    const id = Number(sp.c ?? list[0]?.id ?? 0);
    if (id) current = await aiConversation(id);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: aiTitle(locale) }]}
        actions={
          <div className="flex gap-2">
            <form action={newConversation}>
              <input type="hidden" name="entity_id" value={entityId} />
              <ConfirmButton className="btn-primary">
                <Plus className="size-4" aria-hidden /> {t("ai.new")}
              </ConfirmButton>
            </form>
          </div>
        }
      />
      <AiTabs current="chat" lang={locale} />
      <div className="grid gap-4 p-4 md:grid-cols-[240px_1fr]">
        <MobileFold below="md" label={t("ai.history")}>
          <nav aria-label={t("ai.history")} className="card h-fit p-2 text-sm">
            {list.length === 0 ? (
              <p className="p-2 text-muted">{t("ai.none")}</p>
            ) : (
              <ul>
                {list.map((c) => (
                  <li key={c.id}>
                    <Link
                      href={`/assistant?c=${c.id}`}
                      aria-current={current?.id === c.id ? "page" : undefined}
                      className={`block truncate rounded px-2 py-1.5 ${current?.id === c.id ? "bg-brand-subtle text-brand" : "hover:underline"}`}
                    >
                      {c.title || t("ai.untitled")}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </nav>
        </MobileFold>
        <section className="card p-4">
          {current ? (
            <>
              <div className="mb-2 flex justify-end">
                <form action={deleteConversation}>
                  <input type="hidden" name="conversation" value={current.id} />
                  <ConfirmButton className="btn-secondary" aria-label={t("ai.delete")}>
                    <Trash2 className="size-4" aria-hidden />
                  </ConfirmButton>
                </form>
              </div>
              <Chat conversation={current} />
            </>
          ) : (
            <EmptyState title={t("ai.start")} />
          )}
        </section>
      </div>
    </>
  );
}
