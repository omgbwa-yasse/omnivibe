import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Appels d'offres" };

type Row = {
  id: number;
  number: string;
  title: string;
  state: string;
  state_label: string;
  deadline: string | null;
  bids: number;
  invited: number;
};

/** Add-on purchases_tender: a need sent to several suppliers, bids compared, the chosen one ordered. */
export default async function TendersPage() {
  let d: { items: Row[]; can_manage: boolean };
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    d = await request("GET", `/purchases_tender/tenders?entity=${eid}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: "Achats", href: "/apps/purchases" }, { label: "Appels d'offres" }]} />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Appels d&apos;offres</h1>
        {d.can_manage && (
          <AddonButton
            path="/purchases_tender/tenders"
            page="/purchases/tenders"
            label="Créer"
            fields={{ entity: eid }}
            ok="Appel d'offres créé."
            primary
          >
            <label className="flex flex-1 flex-col text-xs text-muted">
              Objet
              <input
                name="title"
                required
                placeholder="Ciment pour le chantier du marché"
                className="input text-sm text-fg"
              />
            </label>
            <label className="flex flex-col text-xs text-muted">
              Date limite
              <input name="deadline" type="date" className="input w-auto text-sm text-fg" />
            </label>
          </AddonButton>
        )}
        {d.items.length === 0 && <p className="text-muted">Aucun appel d&apos;offres.</p>}
        <ul className="flex flex-col gap-1">
          {d.items.map((t) => (
            <li key={t.id}>
              <Link
                href={`/purchases/tenders/${t.id}`}
                className="card flex flex-wrap items-baseline gap-x-3 p-3 text-sm hover:border-brand"
              >
                <span className="w-28 text-muted">{t.number}</span>
                <span className="min-w-48 flex-1 font-medium">{t.title}</span>
                <span className="text-muted">
                  {t.bids}/{t.invited} offre(s){t.deadline && ` · avant le ${formatDate(t.deadline, "fr")}`}
                </span>
                <span>{t.state_label}</span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
