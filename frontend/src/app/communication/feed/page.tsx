import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { AckButton } from "./ack-button";

export const metadata: Metadata = { title: "Annonces internes" };

type Item = {
  id: number;
  title: string;
  body: string;
  pinned: boolean;
  requires_ack: boolean;
  acknowledged: boolean;
  published_at: string | null;
};

/** F11 — the internal announcements addressed to me, pinned first; read receipt when asked. */
export default async function FeedPage() {
  let items: Item[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    items = (await request<{ items: Item[] }>("GET", `/communication/feed?entity=${entity.id}`)).items;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Communication", href: "/apps/communication" },
          { label: "Annonces internes" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-3 p-4">
        <div className="flex items-center">
          <h1 className="text-xl font-semibold">Annonces internes</h1>
          <Link href="/apps/communication/announcements" className="btn-secondary ml-auto">
            Gérer les annonces
          </Link>
        </div>
        {items.length === 0 && <p className="text-muted">Aucune annonce pour le moment.</p>}
        {items.map((a) => (
          <article key={a.id} className={`card flex flex-col gap-2 p-4 ${a.pinned ? "border-brand" : ""}`}>
            <header className="flex items-baseline gap-2">
              <h2 className="font-semibold">{a.title}</h2>
              {a.pinned && <span className="text-xs text-brand">Épinglée</span>}
              <span className="ml-auto text-xs text-muted">
                {a.published_at && new Date(a.published_at).toLocaleDateString("fr-FR")}
              </span>
            </header>
            <p className="text-sm whitespace-pre-wrap">{a.body}</p>
            {a.requires_ack &&
              (a.acknowledged ? <p className="text-sm text-success">Lu et confirmé</p> : <AckButton id={a.id} />)}
          </article>
        ))}
      </div>
    </>
  );
}
