import type { Metadata } from "next";
import { Megaphone } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { API_URL, request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Page carrières et sites d'emploi" };

type Data = {
  provider: string;
  admin: boolean;
  careers_enabled: boolean;
  careers_url: string;
  jobs: { number: string; title: string; location: string; deadline: string | null }[];
  boards: {
    id: number;
    name: string;
    code: string;
    active: boolean;
    pulls: number;
    last_pull: string | null;
    applications: number;
    feed: string | null;
  }[];
  received: {
    id: number;
    opening: string;
    board: string;
    candidate: string;
    application: number | null;
    channel: string;
    at: string;
  }[];
};

const PAGE = "/recruitment/job-boards";

/** Add-on recruitment_job_boards: careers page, job boards' feeds and the applications they brought. */
export default async function JobBoardsPage() {
  let data: Data;
  let entity: number;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    entity = e.id;
    data = await request("GET", `/recruitment_job_boards/overview?entity=${entity}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });
  const base = API_URL.replace(/\/api\/v1$/, "");
  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Recrutement", href: "/recruitment" }, { label: "Page carrières et sites d'emploi" }]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Megaphone size={20} aria-hidden /> Page carrières et sites d&apos;emploi
        </h1>
        <section className="card flex flex-col gap-1 p-3 text-sm">
          <p>
            {data.careers_enabled ? (
              <>
                Page carrières publique :{" "}
                <a href={data.careers_url} className="underline" target="_blank" rel="noreferrer">
                  {data.careers_url}
                </a>
              </>
            ) : (
              "La page carrières est fermée (paramètre P02)."
            )}
          </p>
          <p className="text-muted">
            {data.jobs.length} offre(s) visible(s) : publiées, non internes, date limite non dépassée.
            {data.jobs.length > 0 && ` ${data.jobs.map((j) => j.title).join(", ")}.`}
          </p>
        </section>
        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Sites d&apos;emploi</h2>
          {data.boards.length === 0 && <p className="text-sm text-muted">Aucun site déclaré.</p>}
          {data.boards.map((b) => (
            <div key={b.id} className="card flex flex-col gap-2 p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{b.name}</span>
                <span className="text-sm text-muted">
                  flux lu {b.pulls} fois{b.last_pull ? `, dernière fois le ${when.format(new Date(b.last_pull))}` : ""}{" "}
                  · {b.applications} candidature(s)
                </span>
                <span className="flex-1" />
                <Badge tone={b.active ? "success" : "neutral"}>{b.active ? "Actif" : "Arrêté"}</Badge>
              </div>
              {b.feed && (
                <p className="break-all text-xs text-muted">
                  Flux XML (format Indeed) à donner au site : <code>{base + b.feed}</code>
                </p>
              )}
              <div className="flex flex-wrap gap-2">
                {data.provider === "demo" && data.admin && (
                  <AddonButton
                    path={`/recruitment_job_boards/boards/${b.id}/simulate`}
                    page={PAGE}
                    fields={{ entity }}
                    label="Simuler une candidature"
                    ok="Candidature reçue."
                    primary
                  />
                )}
                {data.admin && (
                  <AddonButton
                    path="/recruitment_job_boards/boards"
                    page={PAGE}
                    fields={{ entity, id: b.id, active: b.active ? "0" : "1" }}
                    label={b.active ? "Arrêter le flux" : "Reprendre le flux"}
                    ok="Enregistré."
                  />
                )}
              </div>
            </div>
          ))}
          {data.admin && (
            <AddonButton
              path="/recruitment_job_boards/boards"
              page={PAGE}
              fields={{ entity }}
              label="Ajouter le site"
              ok="Site ajouté."
            >
              <label className="flex items-center gap-1 text-sm">
                Nom
                <input name="name" required className="input" placeholder="Indeed, Emploi.cm…" />
              </label>
            </AddonButton>
          )}
        </section>
        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Candidatures reçues en ligne</h2>
          {data.received.length === 0 && <p className="text-sm text-muted">Aucune.</p>}
          {data.received.map((r) => (
            <div key={r.id} className="card flex flex-wrap items-center gap-2 p-3 text-sm">
              <span className="font-medium">{r.candidate}</span>
              <span className="text-muted">
                offre {r.opening} · {r.board} · {when.format(new Date(r.at))}
              </span>
              <span className="flex-1" />
              {r.application && (
                <a href={`/recruitment/applications/${r.application}`} className="underline">
                  Voir la candidature
                </a>
              )}
            </div>
          ))}
        </section>
      </div>
    </>
  );
}
