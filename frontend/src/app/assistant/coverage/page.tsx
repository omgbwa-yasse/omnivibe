import type { Metadata } from "next";

import { AiTabs, aiSettingsCrumbs } from "@/components/ai-tabs";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

type Row = { module: string; resources: number; actions: number; routes: number; kit: boolean; visible: boolean };

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).locale === "en" ? "Access per module" : "Accès par module" };
}

/** Module 140 — what the AI can reach in each enabled module, always within the rights of the person asking. */
export default async function CoveragePage() {
  const { locale } = await getT();
  const en = locale === "en";
  let rows: Row[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    rows = (await request<{ data: Row[] }>("GET", `/ai_gateway/coverage?entity=${entity.id}`)).data;
  } catch (error) {
    return (
      <>
        <AiTabs current="coverage" lang={locale} />
        <ApiErrorState error={error instanceof NoEntity ? "No entity" : error} />
      </>
    );
  }
  return (
    <>
      <ControlPanel
        crumbs={aiSettingsCrumbs(locale, en ? "Access per module" : "Accès par module", en ? "Settings" : "Paramètres")}
      />
      <AiTabs current="coverage" lang={locale} />
      <div className="space-y-3 p-4">
        <p className="text-sm text-muted">
          {en
            ? `${rows.length} modules are reachable by the AI. It never goes beyond the rights of the person asking; module policies and hidden fields are set in « Policies and MCP keys ».`
            : `${rows.length} modules sont accessibles à l'IA. Elle ne dépasse jamais les droits de la personne qui demande ; les politiques par module et les champs masqués se règlent dans « Politiques et clés MCP ».`}
        </p>
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-start text-muted">
              <tr>
                <th className="px-3 py-2 text-start">Module</th>
                <th className="px-3 py-2 text-end">{en ? "Resources" : "Ressources"}</th>
                <th className="px-3 py-2 text-end">Actions</th>
                <th className="px-3 py-2 text-end">{en ? "Other routes" : "Autres routes"}</th>
                <th className="px-3 py-2 text-start">{en ? "Visible to me" : "Visible pour moi"}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((r) => (
                <tr key={r.module}>
                  <td className="px-3 py-1.5 font-mono">{r.module}</td>
                  <td className="px-3 py-1.5 text-end">{r.resources}</td>
                  <td className="px-3 py-1.5 text-end">{r.actions}</td>
                  <td className="px-3 py-1.5 text-end">{r.routes}</td>
                  <td className="px-3 py-1.5">{r.visible ? "✓" : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
