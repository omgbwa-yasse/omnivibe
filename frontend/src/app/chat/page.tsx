import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";

import Link from "next/link";

import { modulesFor } from "@/lib/api";

import { ChatApp } from "./chat-app";
import { wpConversations } from "./workplaces/actions";
import { WorkplacesSection } from "./workplaces/section";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Chat" : "Messagerie interne" };
}

/** Module 15 — internal chat: channels, discussions, threads (polling every few seconds). */
export default async function ChatPage({
  searchParams,
}: {
  searchParams: Promise<{ channel?: string; section?: string }>;
}) {
  const { locale } = await getT();
  const { channel, section } = await searchParams;
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? "No entity" : error} />;
  }
  // Add-on chat_workplaces: a « Espaces de travail » section next to the chat when it is installed.
  const withSpaces = (await modulesFor(entityId).catch(() => [])).some(
    (m) => m.name === "chat_workplaces" && m.enabled !== false,
  );
  const spaces = withSpaces && section === "workplaces";
  const tab = (on: boolean) => `rounded-md px-3 py-1 text-sm ${on ? "bg-brand text-white" : "hover:bg-canvas"}`;
  return (
    <>
      <ControlPanel crumbs={[{ label: locale === "en" ? "Chat" : "Messagerie interne" }]}>
        {withSpaces && (
          <nav className="flex gap-1" aria-label="Sections de la messagerie">
            <Link href="/chat" className={tab(!spaces)} aria-current={!spaces ? "page" : undefined}>
              {locale === "en" ? "Chat" : "Messagerie"}
            </Link>
            <Link href="/chat?section=workplaces" className={tab(spaces)} aria-current={spaces ? "page" : undefined}>
              {locale === "en" ? "Workplaces" : "Espaces de travail"}
            </Link>
          </nav>
        )}
      </ControlPanel>
      {spaces ? (
        <WorkplacesSection entityId={entityId} initial={await wpConversations(entityId).catch(() => [])} />
      ) : (
        <ChatApp
          entityId={entityId}
          lang={locale === "en" ? "en" : "fr"}
          initialChannel={channel && /^\d+$/.test(channel) ? Number(channel) : null}
        />
      )}
    </>
  );
}
