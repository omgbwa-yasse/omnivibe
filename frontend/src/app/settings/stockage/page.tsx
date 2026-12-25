import type { Metadata } from "next";
import { CircleCheck, CircleX } from "lucide-react";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { listModules, request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { AssignForm, SpaceButtons, SpaceDialog, UnassignButton, type ProviderInfo, type SpaceRow } from "./forms";

export const metadata: Metadata = { title: "Espaces de stockage" };

type Assignment = { id: number; app: string; purpose: string; space_id: number; space: string };

/** Core storage spaces of the entity, and which application (or need) uses which space. */
export default async function StoragePage() {
  const { t } = await getT();
  let entityId = 0;
  let providers: ProviderInfo[], spaces: SpaceRow[], rows: Assignment[];
  let apps: { value: string; label: string }[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const [p, s, a, m] = await Promise.all([
      request<{ data: ProviderInfo[] }>("GET", "/storage/providers"),
      request<{ data: SpaceRow[] }>("GET", `/storage/spaces?entity=${entity.id}`),
      request<{ data: Assignment[] }>("GET", `/storage/assignments?entity=${entity.id}`),
      listModules(),
    ]);
    providers = p.data;
    spaces = s.data;
    rows = a.data;
    apps = m
      .filter((x) => x.kind === "module")
      .map((x) => ({ value: x.name, label: t(`apps.${x.name}`, { defaultValue: x.label }) }))
      .sort((x, y) => x.label.localeCompare(y.label));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const appLabel = (code: string) => apps.find((a) => a.value === code)?.label ?? code;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("config.title"), href: "/settings" }, { label: "Espaces de stockage" }]} />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <SpaceDialog entityId={entityId} providers={providers} spaces={spaces} />
          <p className="text-sm text-muted">
            Sans affectation, une application utilise l&apos;espace par défaut, sinon le disque du serveur. Plusieurs
            NAS : créez un espace par NAS, puis cochez les copies de sécurité sur l&apos;espace principal.
          </p>
        </div>
        <section className="card overflow-x-auto" aria-labelledby="spaces">
          <h1 id="spaces" className="px-4 pt-4 text-xl font-medium">
            Espaces de stockage
          </h1>
          <table className="mt-3 w-full text-sm">
            <thead className="bg-gray-50 text-xs text-muted dark:bg-gray-900">
              <tr>
                {["Nom", "Fournisseur", "État", "Copies", "Applications", ""].map((h, i) => (
                  <th key={i} scope="col" className="px-3 py-2 text-start font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {spaces.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-3 py-4 text-muted">
                    Aucun espace : tous les fichiers vont sur le disque du serveur.
                  </td>
                </tr>
              )}
              {spaces.map((s) => (
                <tr key={s.id} className={`border-t border-line ${s.is_active ? "" : "opacity-60"}`}>
                  <td className="px-3 py-2 font-medium">
                    {s.name}
                    {s.is_default && (
                      <span className="ms-2 rounded bg-brand-subtle px-1.5 text-xs text-brand">par défaut</span>
                    )}
                  </td>
                  <td className="px-3 py-2">{s.provider_label}</td>
                  <td className="px-3 py-2">
                    {s.last_check_ok ? (
                      <span className="inline-flex items-center gap-1 text-success-text">
                        <CircleCheck className="size-4" aria-hidden /> Joignable
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-danger-text" title={s.last_error}>
                        <CircleX className="size-4" aria-hidden /> {s.last_error || "Non testé"}
                      </span>
                    )}
                  </td>
                  <td className="px-3 py-2">
                    {s.mirror_ids.length > 0 ? (
                      <>
                        <span>
                          → {spaces.filter((o) => s.mirror_ids.includes(o.id)).map((o) => o.name).join(", ")}
                        </span>
                        <span className="block text-xs text-muted">
                          {s.copies.done} copiées
                          {s.copies.pending > 0 && ` · ${s.copies.pending} en attente`}
                          {s.copies.failed > 0 && (
                            <span className="text-danger-text"> · {s.copies.failed} en échec</span>
                          )}
                          {s.mirror_mode === "sync" && " · avant confirmation"}
                        </span>
                      </>
                    ) : s.mirror_of.length > 0 ? (
                      <span className="text-muted">copie de {s.mirror_of.join(", ")}</span>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="px-3 py-2">{s.apps.map(appLabel).join(", ") || "—"}</td>
                  <td className="px-3 py-1">
                    <span className="flex justify-end gap-1">
                      <SpaceDialog entityId={entityId} providers={providers} space={s} spaces={spaces} />
                      <SpaceButtons id={s.id} mirrored={s.mirror_ids.length > 0} />
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <section className="card p-4" aria-labelledby="assign">
          <h2 id="assign" className="mb-1 font-medium">
            Affectations
          </h2>
          <p className="mb-3 text-sm text-muted">
            Choisissez l&apos;espace d&apos;une application, pour tous ses fichiers ou pour un besoin précis (par
            exemple « attachments » pour les pièces jointes des fiches).
          </p>
          {spaces.length > 0 && <AssignForm entityId={entityId} apps={apps} spaces={spaces} />}
          <ul className="mt-3 divide-y divide-line text-sm">
            {rows.map((a) => (
              <li key={a.id} className="flex items-center gap-2 py-2">
                <span className="font-medium">{appLabel(a.app)}</span>
                {a.purpose && <span className="text-muted">· {a.purpose}</span>}
                <span>→ {a.space}</span>
                <span className="ms-auto">
                  <UnassignButton id={a.id} />
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
