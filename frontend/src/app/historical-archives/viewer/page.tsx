import type { Metadata } from "next";
import Link from "next/link";
import { BookOpen } from "lucide-react";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Visionneuse des archives" };

type Unit = { id: number; reference_code: string; title: string };
type Stats = {
  days: number;
  total: number;
  portal: number;
  visitors: number;
  top: (Unit & { views: number })[];
  units: (Unit & { files: number })[];
};

/** Add-on historical_archives_viewer: units with digitizations, and the most consulted ones. */
export default async function ViewerHome() {
  let data: Stats;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    data = await request("GET", `/historical_archives_viewer/stats?entity=${e.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Archives historiques", href: "/apps/historical_archives" },
          { label: "Visionneuse" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <BookOpen size={20} aria-hidden /> Visionneuse des archives
        </h1>
        <p className="text-sm text-muted">
          {data.total} page(s) lue(s) en {data.days} jours, dont {data.portal} sur le portail par {data.visitors}{" "}
          visiteur(s).
        </p>
        {data.top.length > 0 && (
          <section className="flex flex-col gap-2">
            <h2 className="font-medium">Les plus consultées</h2>
            <ol className="flex flex-col gap-1 text-sm">
              {data.top.map((u) => (
                <li key={u.id}>
                  <Link href={`/historical-archives/viewer/${u.id}`} className="underline">
                    {u.reference_code} · {u.title}
                  </Link>{" "}
                  <span className="text-muted">({u.views} page(s) lue(s))</span>
                </li>
              ))}
            </ol>
          </section>
        )}
        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Unités numérisées</h2>
          {data.units.length === 0 && <p className="text-sm text-muted">Aucune unité n&apos;a de fichier.</p>}
          <ul className="flex flex-col gap-1">
            {data.units.map((u) => (
              <li key={u.id} className="card flex flex-wrap items-center gap-2 px-3 py-2 text-sm">
                <Link href={`/historical-archives/viewer/${u.id}`} className="font-medium underline">
                  {u.reference_code}
                </Link>
                <span>{u.title}</span>
                <span className="flex-1" />
                <span className="text-muted">{u.files} fichier(s)</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
