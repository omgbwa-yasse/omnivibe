import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { type Op, PublicationOps } from "./op-form";
import { NETWORK, SocialTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).locale === "en" ? "Social networks" : "Réseaux sociaux" };
}

type Post = {
  id: number;
  content_id: number;
  title: string;
  body: string;
  date: string;
  time: string | null;
  content_status: string;
  network: string;
  account: string;
  demo: boolean;
  state: "scheduled" | "published" | "failed";
  error: string;
  url: string;
  comments: number;
  to_handle: number;
};
type Board = {
  waiting: Post[];
  failed: Post[];
  published: Post[];
  targets: { value: string }[];
  to_handle: number;
  can_compose: boolean;
  can_operate: boolean;
};

/** Add-on « Réseaux sociaux » of Marketing: what failed, what is waiting, what is out. */
export default async function SocialPage() {
  const { locale } = await getT();
  const en = locale === "en";
  let board: Board;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    board = await request<Board>("GET", `/marketing_social_publish/board?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const day = (p: Post) =>
    new Date(`${p.date}T00:00:00`).toLocaleDateString(en ? "en-GB" : "fr-FR", {
      weekday: "short",
      day: "numeric",
      month: "short",
    }) + (p.time ? ` · ${p.time.slice(0, 5)}` : "");
  const ops = (p: Post): Op[] => {
    if (p.state === "published")
      return p.demo ? [{ op: "simulate_comment", label: en ? "Simulate a comment" : "Simuler un commentaire" }] : [];
    const publish = {
      op: "publish_now",
      label: p.state === "failed" ? (en ? "Try again" : "Réessayer") : en ? "Publish now" : "Publier maintenant",
    };
    const cancel = {
      op: "cancel",
      label: en ? "Cancel" : "Annuler",
      confirm: en ? "Cancel this publication?" : "Annuler cette publication ?",
    };
    return p.content_status === "in_review" ? [cancel] : [publish, cancel];
  };
  const groups = [
    { key: "failed", title: en ? "Not published" : "En échec", posts: board.failed },
    { key: "waiting", title: en ? "Scheduled" : "Programmées", posts: board.waiting },
    { key: "published", title: en ? "Published" : "Publiées", posts: board.published },
  ].filter((g) => g.posts.length);
  const write = board.can_compose && (
    <Link href="/marketing/social/new" className="btn-primary whitespace-nowrap">
      {en ? "New post" : "Nouvelle publication"}
    </Link>
  );
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Marketing", href: "/apps/marketing" },
          { label: en ? "Social networks" : "Réseaux sociaux" },
        ]}
        actions={board.targets.length > 0 && write}
      />
      <SocialTabs current="posts" en={en} toHandle={board.to_handle} />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-6 p-4">
        {board.targets.length === 0 ? (
          <EmptyState
            title={
              en
                ? "No Facebook, Instagram or LinkedIn page is connected"
                : "Aucune page Facebook, Instagram ou LinkedIn connectée"
            }
            hint={
              en
                ? "Connect an account to publish and read the comments."
                : "Connectez un compte pour publier et lire les commentaires."
            }
            action={
              <Link href="/marketing/social/accounts" className="btn-primary">
                {en ? "Connect an account" : "Connecter un compte"}
              </Link>
            }
          />
        ) : (
          groups.length === 0 && (
            <EmptyState title={en ? "No post yet" : "Aucune publication pour le moment"} action={write} />
          )
        )}
        {groups.map((g) => (
          <section key={g.key} aria-labelledby={`group-${g.key}`} className="flex flex-col gap-2">
            <h2 id={`group-${g.key}`} className="font-semibold">
              {g.title} <span className="font-normal text-muted tabular-nums">{g.posts.length}</span>
            </h2>
            <ul className="card divide-y divide-line">
              {g.posts.map((p) => (
                <li key={p.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
                  <div className="min-w-0 flex-1 basis-64">
                    <Link href={`/apps/marketing/contents/${p.content_id}`} className="font-medium hover:underline">
                      {p.title}
                    </Link>
                    <p className="text-sm text-muted">
                      {NETWORK[p.network] ?? p.network} · {p.account} · {day(p)}
                      {p.content_status === "in_review" &&
                        ` · ${en ? "waiting for approval" : "en attente de validation"}`}
                    </p>
                    {p.error && <p className="text-sm text-danger-text">{p.error}</p>}
                  </div>
                  {p.state === "published" && (
                    <div className="flex items-center gap-3 text-sm">
                      <Link href="/marketing/social/comments?box=all" className="hover:underline">
                        {p.comments} {en ? "comment" : "commentaire"}
                        {p.comments > 1 && "s"}
                      </Link>
                      {p.url && !p.demo && (
                        <a href={p.url} target="_blank" rel="noreferrer" className="hover:underline">
                          {en ? "See the post" : "Voir en ligne"}
                        </a>
                      )}
                    </div>
                  )}
                  {board.can_operate && ops(p).length > 0 && <PublicationOps id={p.id} ops={ops(p)} />}
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </>
  );
}
