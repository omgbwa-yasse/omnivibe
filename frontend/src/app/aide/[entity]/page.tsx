import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { type PublicArticle, readHelp } from "../actions";

export const metadata: Metadata = { title: "Centre d'aide" };

/** Public help site of an entity: its public articles, with search. */
export default async function HelpHome({
  params,
  searchParams,
}: {
  params: Promise<{ entity: string }>;
  searchParams: Promise<{ q?: string }>;
}) {
  const { entity } = await params;
  const { q = "" } = await searchParams;
  if (!/^\d+$/.test(entity)) notFound();
  const d = (await readHelp(`${entity}?q=${encodeURIComponent(q)}`)) as {
    entity: string;
    data: PublicArticle[];
  } | null;
  if (!d || !d.entity) notFound();
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-6">
      <h1 className="text-2xl font-semibold">Centre d&apos;aide — {d.entity}</h1>
      <form className="flex gap-2">
        <input
          name="q"
          defaultValue={q}
          className="input flex-1"
          placeholder="Décrivez votre problème…"
          aria-label="Rechercher"
        />
        <button className="btn-primary">Rechercher</button>
      </form>
      {d.data.length === 0 && <p className="text-muted">Aucun article ne correspond.</p>}
      <ul className="flex flex-col gap-2">
        {d.data.map((a) => (
          <li key={a.id} className="card p-4">
            <Link href={`/aide/${entity}/${a.slug}`} className="font-medium text-brand hover:underline">
              {a.title}
            </Link>
            <p className="text-sm text-muted">{a.excerpt}</p>
          </li>
        ))}
      </ul>
    </main>
  );
}
