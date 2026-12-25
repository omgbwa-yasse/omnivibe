import type { Metadata } from "next";
import { Archive, Download, Upload } from "lucide-react";

import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { appBackups, backupJob, type AppBackups, type BackupJob, type BackupReport } from "@/lib/backups";
import { NoEntity, currentEntity } from "@/lib/entity";
import type { Tone } from "@/lib/labels";
import { appName } from "@/lib/nav-labels";

import { confirmImport, createBackup } from "./actions";
import { Refresher } from "./refresher";

type Props = {
  params: Promise<{ module: string }>;
  searchParams: Promise<{ job?: string; error?: string }>;
};

export async function generateMetadata(): Promise<Metadata> {
  return { title: "Sauvegarde" };
}

const STATUS: Record<BackupJob["status"], [string, Tone]> = {
  pending: ["En attente", "neutral"],
  running: ["En cours", "info"],
  ready: ["Prête", "success"],
  done: ["Importée", "success"],
  failed: ["Échec", "danger"],
};

function size(bytes: number): string {
  if (bytes >= 1024 ** 3) return `${(bytes / 1024 ** 3).toFixed(1)} Go`;
  if (bytes >= 1024 ** 2) return `${(bytes / 1024 ** 2).toFixed(1)} Mo`;
  return `${Math.max(1, Math.round(bytes / 1024))} Ko`;
}

const total = (counts: Record<string, number>) => Object.values(counts).reduce((a, b) => a + b, 0);

/** Module 141 — backups of one app for the current entity: make, download, import (simulate, confirm). */
export default async function BackupPage({ params, searchParams }: Props) {
  const { module } = await params;
  const sp = await searchParams;
  const { t, locale, intl } = await getT();
  let data: AppBackups;
  let entityId = 0;
  let current: BackupJob | null = null;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    data = await appBackups(module, entity.id);
    if (sp.job && /^\d+$/.test(sp.job)) current = await backupJob(Number(sp.job)).catch(() => null);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const name = appName(module, t, locale === "en");
  const date = (iso: string) =>
    new Intl.DateTimeFormat(intl, { dateStyle: "short", timeStyle: "short" }).format(new Date(iso));
  const running = [...data.jobs, ...(current ? [current] : [])].some(
    (j) => j.status === "pending" || j.status === "running",
  );

  return (
    <>
      <Refresher active={running} />
      <ControlPanel
        crumbs={[
          { label: t("config.title"), href: "/settings" },
          { label: name, href: `/settings/${module}` },
          { label: "Sauvegarde" },
        ]}
      />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_360px]">
        <div className="flex min-w-0 flex-col gap-4">
          <h1 className="text-xl font-medium">Sauvegarde de {name}</h1>
          {sp.error && (
            <p role="alert" className="card border-danger p-3 text-sm text-danger-text">
              {sp.error}
            </p>
          )}
          {!data.can.backup && !data.can.restore ? (
            <EmptyState title="Vous n'avez pas le droit de sauvegarder ni d'importer cette application." />
          ) : (
            <>
              {current?.kind === "import" && <ImportCard job={current} module={module} date={date} />}

              {data.can.backup && (
                <section className="card p-4" aria-labelledby="make">
                  <h2 id="make" className="mb-1 flex items-center gap-2 font-medium">
                    <Archive className="size-4" aria-hidden /> Créer une sauvegarde
                  </h2>
                  <p className="mb-3 text-sm text-muted">
                    Les données de {name} de l&apos;entité en cours ({data.tables.length} tables, version {data.version}
                    ) : une archive avec la structure et les données en SQL, et les fichiers liés dans des archives
                    séparées.
                  </p>
                  <SubmitForm action={createBackup} label="Créer une sauvegarde" confirm={false}>
                    <input type="hidden" name="module" value={module} />
                    <input type="hidden" name="entity" value={entityId} />
                  </SubmitForm>
                </section>
              )}

              <section className="card p-4" aria-labelledby="history">
                <h2 id="history" className="mb-2 font-medium">
                  Historique
                </h2>
                {data.jobs.length === 0 ? (
                  <p className="text-sm text-muted">Aucune sauvegarde pour l&apos;instant.</p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead className="text-left text-muted">
                        <tr>
                          <th className="py-1 pe-3 font-normal">Date</th>
                          <th className="py-1 pe-3 font-normal">Opération</th>
                          <th className="py-1 pe-3 font-normal">Par</th>
                          <th className="py-1 pe-3 font-normal">État</th>
                          <th className="py-1 pe-3 text-end font-normal">Fiches</th>
                          <th className="py-1 font-normal">Fichiers</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-line">
                        {data.jobs.map((j) => (
                          <tr key={j.id} className="align-top">
                            <td className="py-2 pe-3 whitespace-nowrap">{date(j.created_at)}</td>
                            <td className="py-2 pe-3">
                              {j.kind === "backup" ? (
                                j.automatic ? (
                                  "Sauvegarde automatique (avant import)"
                                ) : (
                                  "Sauvegarde"
                                )
                              ) : (
                                <a
                                  href={`/settings/${module}/backup?job=${j.id}`}
                                  className="text-brand hover:underline"
                                >
                                  Import ({j.report.mode === "copy" ? "copie" : "restauration"})
                                </a>
                              )}
                            </td>
                            <td className="py-2 pe-3">{j.created_by ?? "Omni"}</td>
                            <td className="py-2 pe-3">
                              <Badge tone={STATUS[j.status][1]}>
                                {j.kind === "import" && j.status === "ready"
                                  ? "Simulé, à confirmer"
                                  : STATUS[j.status][0]}
                                {j.status === "running" ? ` ${j.progress} %` : ""}
                              </Badge>
                              {j.error && <span className="block text-xs text-danger-text">{j.error}</span>}
                            </td>
                            <td className="py-2 pe-3 text-end tabular-nums">
                              {j.kind === "backup"
                                ? total(j.counts)
                                : (j.report.created ?? 0) + (j.report.updated ?? 0)}
                            </td>
                            <td className="py-2">
                              <ul className="flex flex-col gap-0.5">
                                {j.downloads.map((d) => (
                                  <li key={d.name}>
                                    <a
                                      href={`/settings/${module}/backup/file/${j.id}/${d.name}`}
                                      className="inline-flex items-center gap-1 text-brand hover:underline"
                                      download
                                    >
                                      <Download className="size-3.5" aria-hidden />
                                      {d.name.includes("-files-")
                                        ? `Fichiers ${d.name.match(/(\d+)\.zip$/)?.[1]}`
                                        : "Archive principale"}
                                      <span className="text-muted">({size(d.size)})</span>
                                    </a>
                                  </li>
                                ))}
                              </ul>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </>
          )}
        </div>

        {data.can.restore && (
          <aside>
            <section className="card p-4" aria-labelledby="import">
              <h2 id="import" className="mb-1 flex items-center gap-2 font-medium">
                <Upload className="size-4" aria-hidden /> Importer une sauvegarde
              </h2>
              <p className="mb-3 text-sm text-muted">
                Une simulation montre d&apos;abord ce qui sera créé, remplacé ou refusé ; rien n&apos;est enregistré
                avant votre confirmation.
              </p>
              <form
                action={`/settings/${module}/backup/upload`}
                method="post"
                encType="multipart/form-data"
                className="flex flex-col gap-3"
              >
                <input type="hidden" name="entity" value={entityId} />
                <label className="flex flex-col gap-1 text-sm">
                  Archive principale (.zip)
                  <input type="file" name="main" accept=".zip,application/zip" required className="input" />
                </label>
                <label className="flex flex-col gap-1 text-sm">
                  Archives de fichiers (facultatif, plusieurs possibles)
                  <input type="file" name="parts" accept=".zip,application/zip" multiple className="input" />
                </label>
                <button type="submit" className="btn-primary w-fit">
                  Simuler l&apos;import
                </button>
              </form>
            </section>
          </aside>
        )}
      </div>
    </>
  );
}

function ImportCard({ job, module, date }: { job: BackupJob; module: string; date: (iso: string) => string }) {
  const r: BackupReport = job.report;
  const done = job.status === "done";
  return (
    <section className="card border-brand p-4" aria-labelledby="sim">
      <h2 id="sim" className="mb-2 font-medium">
        {done ? "Import terminé" : job.status === "failed" ? "Import impossible" : "Simulation de l'import"}
      </h2>
      {job.status === "pending" || job.status === "running" ? (
        <p className="text-sm">Analyse en cours… {job.progress} %</p>
      ) : job.status === "failed" ? (
        <p role="alert" className="text-sm text-danger-text">
          {job.error}
        </p>
      ) : (
        <div className="flex flex-col gap-3 text-sm">
          {r.source && (
            <p>
              Sauvegarde de « {r.source.entity.name} » du {date(r.source.created_at)}, version {r.source.version}
              {r.from_version !== r.to_version && <> — convertie en version {r.to_version}</>}.
            </p>
          )}
          <p className={r.mode === "restore" ? "text-warning-text" : ""}>
            {r.mode === "restore"
              ? "Restauration : les données actuelles de l'application seront remplacées par celles de la sauvegarde. Une sauvegarde automatique est faite juste avant."
              : "Copie : les fiches seront créées dans l'entité en cours, sans toucher à l'entité d'origine."}
          </p>
          <ul className="flex flex-wrap gap-2">
            <li>
              <Badge tone="success">{r.created ?? 0} créées</Badge>
            </li>
            <li>
              <Badge tone="info">{r.updated ?? 0} mises à jour</Badge>
            </li>
            <li>
              <Badge tone={r.deleted ? "warning" : "neutral"}>{r.deleted ?? 0} supprimées</Badge>
            </li>
            <li>
              <Badge>{r.files ?? 0} fichiers</Badge>
            </li>
            {(r.refused?.length ?? 0) > 0 && (
              <li>
                <Badge tone="danger">{r.refused!.length} refusées</Badge>
              </li>
            )}
          </ul>
          {(r.missing_parts?.length ?? 0) > 0 && (
            <p className="text-warning-text">
              Archives de fichiers non déposées : {r.missing_parts!.join(", ")}. Les fiches seront importées sans ces
              fichiers.
            </p>
          )}
          {r.dropped_fields && (
            <p className="text-muted">
              Champs qui n&apos;existent plus, ignorés :{" "}
              {Object.entries(r.dropped_fields)
                .map(([tb, f]) => `${tb} (${f.join(", ")})`)
                .join(" ; ")}
            </p>
          )}
          {(r.unlinked?.length ?? 0) > 0 && (
            <details>
              <summary className="cursor-pointer">
                {r.unlinked!.length} liens vers d&apos;autres applications introuvables (laissés vides)
              </summary>
              <ul className="mt-1 list-disc ps-5 text-muted">
                {r.unlinked!.slice(0, 50).map((u) => (
                  <li key={`${u.table}-${u.pk}-${u.field}`}>
                    {u.table} : {u.field} « {u.value} »
                  </li>
                ))}
              </ul>
            </details>
          )}
          {(r.refused?.length ?? 0) > 0 && (
            <details>
              <summary className="cursor-pointer text-danger-text">Fiches refusées</summary>
              <ul className="mt-1 list-disc ps-5 text-muted">
                {r.refused!.slice(0, 50).map((u) => (
                  <li key={`${u.table}-${u.pk}`}>
                    {u.table} #{u.pk} : {u.reason}
                  </li>
                ))}
              </ul>
            </details>
          )}
          {!done && (
            <SubmitForm
              action={confirmImport}
              label="Confirmer l'import"
              confirm={r.mode === "restore" ? "Remplacer les données actuelles par celles de la sauvegarde ?" : false}
            >
              <input type="hidden" name="job" value={job.id} />
              <input type="hidden" name="module" value={module} />
            </SubmitForm>
          )}
          {done && r.safety_backup && (
            <p className="text-muted">
              La sauvegarde automatique faite avant l&apos;import est dans l&apos;historique.
            </p>
          )}
        </div>
      )}
    </section>
  );
}
