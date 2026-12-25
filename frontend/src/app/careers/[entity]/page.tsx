import type { Metadata } from "next";
import Link from "next/link";

import { readCareers } from "./actions";

export const metadata: Metadata = { title: "Offres d'emploi" };

/** Add-on recruitment_job_boards: public list of the open positions of an entity. */
export default async function CareersPage({ params }: { params: Promise<{ entity: string }> }) {
  const { entity: raw } = await params;
  const entity = Number(raw);
  const data = await readCareers(entity);
  if (!data) {
    return (
      <main className="mx-auto flex min-h-dvh max-w-md items-center p-5">
        <p role="alert" className="card w-full p-6 text-center">
          Cette page n&apos;est pas disponible.
        </p>
      </main>
    );
  }
  return (
    <main className="mx-auto flex min-h-dvh max-w-3xl flex-col gap-4 p-4">
      <header>
        <p className="text-sm text-muted">{data.entity}</p>
        <h1 className="text-xl font-semibold">Offres d&apos;emploi</h1>
        {data.intro && <p className="mt-1 text-sm">{data.intro}</p>}
      </header>
      {data.jobs.length === 0 && (
        <p className="card p-6 text-center text-muted">Aucune offre ouverte pour l&apos;instant.</p>
      )}
      <ul className="flex flex-col gap-2">
        {data.jobs.map((j) => (
          <li key={j.number}>
            <Link href={`/careers/${entity}/${j.number}`} className="card flex flex-col gap-1 p-4 hover:border-primary">
              <span className="font-medium">{j.title}</span>
              <span className="text-sm text-muted">
                {[j.location, j.contract, j.salary].filter(Boolean).join(" · ")}
                {j.deadline && ` · jusqu'au ${new Date(j.deadline).toLocaleDateString("fr-FR")}`}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
