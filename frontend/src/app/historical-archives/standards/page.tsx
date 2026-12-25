import type { Metadata } from "next";
import Link from "next/link";
import { FileCode2 } from "lucide-react";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { API_URL, request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ImportForm } from "./import-form";

export const metadata: Metadata = { title: "Normes d'échange des archives" };

type Fonds = { id: number; reference_code: string; title: string; status: string };
type Overview = {
  oai: {
    enabled: boolean;
    records: number;
    deleted: number;
    harvests: number;
    last: { verb: string; prefix: string; returned: number; error: string; at: string }[];
  };
  fonds: Fonds[];
  creators: { id: number; identifier: string; name: string }[];
  jobs: {
    id: number;
    kind: string;
    filename: string;
    dry_run: boolean;
    ok: boolean;
    user: string;
    at: string;
    report: { errors?: string[]; created?: number | string[]; units?: number; records?: number };
  }[];
};

const when = (iso: string) =>
  new Date(iso).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short", timeZone: "Africa/Douala" });

/** Add-on historical_archives_ead: OAI-PMH repository, EAD and EAC-CPF imports and exports. */
export default async function StandardsPage() {
  let data: Overview;
  let entity: number;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    entity = e.id;
    data = await request("GET", `/historical_archives_ead/overview?entity=${e.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const oaiUrl = `${API_URL}/historical_archives_ead/oai/${entity}`;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Archives historiques", href: "/apps/historical_archives" },
          { label: "Normes d'échange" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-6 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <FileCode2 size={20} aria-hidden /> Normes d&apos;échange : EAD, EAC-CPF, OAI-PMH
        </h1>

        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Entrepôt OAI-PMH</h2>
          {data.oai.enabled ? (
            <p className="text-sm">
              Ouvert au moissonnage : <code className="break-all">{oaiUrl}?verb=Identify</code>
            </p>
          ) : (
            <p className="text-sm text-muted">
              Fermé. Ouvrez-le dans les{" "}
              <Link href="/settings/historical_archives_ead" className="underline">
                paramètres de l&apos;add-on
              </Link>{" "}
              (P01) pour que les catalogues nationaux moissonnent vos descriptions publiées.
            </p>
          )}
          <p className="text-sm text-muted">
            {data.oai.records} notice(s) exposée(s) (celles que montre le portail), {data.oai.deleted} retirée(s),{" "}
            {data.oai.harvests} requête(s) de moissonnage reçue(s). Formats : Dublin Core (oai_dc) et EAD (oai_ead), un
            ensemble par fonds.
          </p>
          {data.oai.last.length > 0 && (
            <ul className="flex flex-col gap-1 text-sm">
              {data.oai.last.map((h) => (
                <li key={h.at + h.verb} className="text-muted">
                  {when(h.at)} · {h.verb || "—"} {h.prefix} ·{" "}
                  {h.error ? `erreur ${h.error}` : `${h.returned} élément(s)`}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Importer un instrument de recherche (EAD 2002)</h2>
          <p className="text-sm text-muted">
            La simulation vérifie les cotes, les producteurs et les index sans rien écrire. L&apos;import crée les
            unités, les producteurs absents et rattache les termes de l&apos;index.
          </p>
          <ImportForm kind="ead" entity={entity} fonds={data.fonds} />
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Importer des producteurs (EAC-CPF)</h2>
          <p className="text-sm text-muted">
            Une notice est créée, ou mise à jour si son identifiant (recordId) existe déjà ; les relations entre
            producteurs connus sont reprises.
          </p>
          <ImportForm kind="eac" entity={entity} />
        </section>

        <section className="grid gap-4 md:grid-cols-2">
          <div className="flex flex-col gap-2">
            <h2 className="font-medium">Exporter un fonds en EAD</h2>
            {data.fonds.length === 0 && <p className="text-sm text-muted">Aucun fonds.</p>}
            <ul className="flex flex-col gap-1 text-sm">
              {data.fonds.map((f) => (
                <li key={f.id}>
                  <a href={`/historical-archives/standards/ead/${f.id}`} className="underline" data-no-viewer>
                    {f.reference_code}
                  </a>{" "}
                  {f.title}
                </li>
              ))}
            </ul>
          </div>
          <div className="flex flex-col gap-2">
            <h2 className="font-medium">Exporter un producteur en EAC-CPF</h2>
            {data.creators.length === 0 && <p className="text-sm text-muted">Aucun producteur.</p>}
            <ul className="flex flex-col gap-1 text-sm">
              {data.creators.map((c) => (
                <li key={c.id}>
                  <a href={`/historical-archives/standards/eac/${c.id}`} className="underline" data-no-viewer>
                    {c.identifier}
                  </a>{" "}
                  {c.name}
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Journal des imports</h2>
          {data.jobs.length === 0 && <p className="text-sm text-muted">Aucun import pour l&apos;instant.</p>}
          <ul className="flex flex-col gap-1">
            {data.jobs.map((j) => (
              <li key={j.id} className="card flex flex-wrap items-center gap-2 px-3 py-2 text-sm">
                <span className="font-medium">{j.kind.toUpperCase()}</span>
                <span>{j.filename || "fichier sans nom"}</span>
                <span className="text-muted">{j.dry_run ? "simulation" : "import"}</span>
                <span className={j.ok ? "text-success" : "text-danger"}>
                  {j.ok ? "réussi" : (j.report.errors?.[0] ?? "refusé")}
                </span>
                <span className="flex-1" />
                <span className="text-muted">
                  {j.user} · {when(j.at)}
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
