import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { type PublicArticle, readHelp } from "../../actions";
import { Vote } from "./vote";

export const metadata: Metadata = { title: "Article d'aide" };

export default async function HelpArticle({ params }: { params: Promise<{ entity: string; slug: string }> }) {
  const { entity, slug } = await params;
  if (!/^\d+$/.test(entity) || !/^[\w-]+$/.test(slug)) notFound();
  const a = (await readHelp(`${entity}/${slug}`)) as PublicArticle | null;
  if (!a) notFound();
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-6">
      <Link href={`/aide/${entity}`} className="text-sm text-brand hover:underline">
        ← Tous les articles
      </Link>
      <h1 className="text-2xl font-semibold">{a.title}</h1>
      {a.category && <p className="text-sm text-muted">{a.category}</p>}
      <article className="whitespace-pre-line leading-relaxed">{a.body}</article>
      <Vote entity={Number(entity)} slug={slug} />
    </main>
  );
}
