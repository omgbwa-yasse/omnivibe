import type { Metadata } from "next";
import Link from "next/link";

import { readJob } from "../actions";
import { ApplyForm } from "./apply-form";

export const metadata: Metadata = { title: "Offre d'emploi" };

/** Add-on recruitment_job_boards: one open position and its application form. */
export default async function JobPage({
  params,
  searchParams,
}: {
  params: Promise<{ entity: string; number: string }>;
  searchParams: Promise<{ source?: string }>;
}) {
  const { entity: raw, number } = await params;
  const { source } = await searchParams;
  const entity = Number(raw);
  const data = await readJob(entity, number);
  if (!data) {
    return (
      <main className="mx-auto flex min-h-dvh max-w-md flex-col items-center justify-center gap-3 p-5">
        <p role="alert" className="card w-full p-6 text-center">
          Cette offre n&apos;est plus ouverte.
        </p>
        <Link href={`/careers/${raw}`} className="underline">
          Voir les autres offres
        </Link>
      </main>
    );
  }
  const j = data.job;
  return (
    <main className="mx-auto flex min-h-dvh max-w-3xl flex-col gap-4 p-4">
      <header>
        <Link href={`/careers/${entity}`} className="text-sm text-muted underline">
          {data.entity} · toutes les offres
        </Link>
        <h1 className="text-xl font-semibold">{j.title}</h1>
        <p className="text-sm text-muted">
          {[j.unit, j.location, j.contract, j.salary].filter(Boolean).join(" · ")}
          {j.deadline && ` · candidatures jusqu'au ${new Date(j.deadline).toLocaleDateString("fr-FR")}`}
        </p>
      </header>
      {j.description && (
        <section>
          <h2 className="font-medium">Le poste</h2>
          <p className="whitespace-pre-line text-sm">{j.description}</p>
        </section>
      )}
      {j.profile && (
        <section>
          <h2 className="font-medium">Le profil</h2>
          <p className="whitespace-pre-line text-sm">{j.profile}</p>
        </section>
      )}
      <ApplyForm
        entity={entity}
        number={j.number}
        source={source && /^[\w-]{1,30}$/.test(source) ? source : ""}
        privacy={data.privacy}
        extensions={data.extensions}
        maxMb={data.max_mb}
      />
    </main>
  );
}
