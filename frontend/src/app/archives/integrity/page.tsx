import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Intégrité des archives" };

type Status = {
  seals: number;
  head: string;
  unsealed: number;
  checks: { at: string; ok: boolean; checked: number; broken: number[]; altered: number[]; missing: number[] }[];
};

/** Add-on evidential_archiving: the sealed chain and its verifications. */
export default async function IntegrityPage() {
  let data: Status;
  try {
    const entity = await currentEntity();
    data = await request<Status>("GET", `/evidential_archiving/status?entity=${entity?.id ?? ""}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium", timeStyle: "short" });
  return (
    <>
      <ControlPanel crumbs={[{ label: "Archivage", href: "/archives" }, { label: "Intégrité" }]} />
      <div className="flex max-w-4xl flex-col gap-4 p-4 text-sm">
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-lg border border-line p-3">
            <p className="text-muted">Versions scellées</p>
            <p className="text-2xl font-semibold">{data.seals}</p>
          </div>
          <div className="rounded-lg border border-line p-3">
            <p className="text-muted">En attente de scellement</p>
            <p className="text-2xl font-semibold">{data.unsealed}</p>
          </div>
          <div className="rounded-lg border border-line p-3">
            <p className="text-muted">Dernier maillon</p>
            <p className="break-all font-mono text-xs">{data.head || "—"}</p>
          </div>
        </div>
        <h2 className="text-base font-semibold">Vérifications</h2>
        {data.checks.length ? (
          <table className="w-full">
            <thead>
              <tr className="text-start text-muted">
                <th className="text-start">Date</th>
                <th className="text-start">Résultat</th>
                <th className="text-start">Scellés contrôlés</th>
                <th className="text-start">Écarts</th>
              </tr>
            </thead>
            <tbody>
              {data.checks.map((c) => (
                <tr key={c.at} className="border-t border-line">
                  <td>{when.format(new Date(c.at))}</td>
                  <td>
                    <Badge tone={c.ok ? "success" : "danger"}>{c.ok ? "Intègre" : "Écart"}</Badge>
                  </td>
                  <td>{c.checked}</td>
                  <td>
                    {[
                      c.broken.length && `chaîne : ${c.broken.join(", ")}`,
                      c.altered.length && `fichiers modifiés : ${c.altered.join(", ")}`,
                      c.missing.length && `fichiers absents : ${c.missing.join(", ")}`,
                    ]
                      .filter(Boolean)
                      .join(" · ") || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <EmptyState title="Aucune vérification" hint="La vérification passe chaque nuit." />
        )}
      </div>
    </>
  );
}
