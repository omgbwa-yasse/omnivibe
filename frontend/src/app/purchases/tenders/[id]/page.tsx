import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Appel d'offres" };

type Line = { id: number; label: string; quantity: string; best: string };
type Bid = {
  id: number;
  supplier: string;
  supplier_id: string;
  email: boolean;
  received: boolean;
  total: string;
  lead_days: number | null;
  notes: string;
  best: boolean;
  prices: Record<string, string>;
};
type Tender = {
  id: number;
  number: string;
  title: string;
  state: string;
  state_label: string;
  deadline: string | null;
  order: string;
  lines: Line[];
  bids: Bid[];
  can_manage: boolean;
  suppliers: { id: string; name: string }[];
};
const fmt = (v: string) => Number(v).toLocaleString("fr-FR");

/** Add-on purchases_tender: lines, consulted suppliers, bids side by side, award. */
export default async function TenderPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let t: Tender;
  try {
    t = await request("GET", `/purchases_tender/tenders/${encodeURIComponent(id)}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/purchases/tenders/${t.id}`;
  const base = `/purchases_tender/tenders/${t.id}`;
  const draft = t.state === "draft";
  const open = t.state === "open";
  const invited = new Set(t.bids.map((b) => b.supplier_id));
  const others = t.suppliers.filter((s) => !invited.has(s.id));
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Achats", href: "/apps/purchases" },
          { label: "Appels d'offres", href: "/purchases/tenders" },
          { label: t.number },
        ]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">
            {t.number} · {t.title}
          </h1>
          <span className="rounded-full bg-brand-subtle px-2 py-0.5 text-xs text-brand">{t.state_label}</span>
          {t.deadline && <span className="text-sm text-muted">avant le {formatDate(t.deadline, "fr")}</span>}
          {t.can_manage && (draft || open) && (
            <span className="ml-auto flex gap-2">
              {draft && (
                <AddonButton
                  path={`${base}/open`}
                  page={page}
                  label="Lancer l'appel d'offres"
                  ok="Appel d'offres lancé."
                  primary
                />
              )}
              <AddonButton path={`${base}/cancel`} page={page} label="Annuler" ok="Annulé." />
            </span>
          )}
        </div>
        {t.order && <p className="text-success">Attribué : bon de commande {t.order} créé.</p>}

        <section className="card overflow-x-auto p-4">
          <h2 className="mb-2 font-semibold">Comparatif</h2>
          {t.lines.length === 0 ? (
            <p className="text-sm text-muted">Ajoutez les articles demandés.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left align-bottom text-muted">
                  <th className="py-1">Article</th>
                  <th className="text-right">Qté</th>
                  {t.bids.map((b) => (
                    <th key={b.id} className="px-2 text-right">
                      {b.supplier}
                      {!b.received && <span className="block text-xs font-normal">en attente</span>}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {t.lines.map((l) => (
                  <tr key={l.id} className="border-t border-line">
                    <td className="py-1">{l.label}</td>
                    <td className="text-right">{l.quantity}</td>
                    {t.bids.map((b) => {
                      const p = b.prices[String(l.id)];
                      return (
                        <td
                          key={b.id}
                          className={`px-2 text-right tabular-nums ${p && p === l.best ? "font-semibold text-success" : ""}`}
                        >
                          {p ? fmt(p) : "—"}
                        </td>
                      );
                    })}
                  </tr>
                ))}
                <tr className="border-t-2 border-line font-medium">
                  <td className="py-1">Total</td>
                  <td />
                  {t.bids.map((b) => (
                    <td key={b.id} className={`px-2 text-right tabular-nums ${b.best ? "text-success" : ""}`}>
                      {b.received ? `${fmt(b.total)} XAF` : ""}
                      {b.lead_days != null && (
                        <span className="block text-xs font-normal text-muted">{b.lead_days} j</span>
                      )}
                    </td>
                  ))}
                </tr>
                {t.can_manage && open && (
                  <tr>
                    <td colSpan={2} />
                    {t.bids.map((b) => (
                      <td key={b.id} className="px-2 pt-2 text-right">
                        {b.received && (
                          <AddonButton
                            path={`${base}/award`}
                            page={page}
                            label="Attribuer"
                            fields={{ bid: b.id }}
                            ok="Bon de commande créé."
                            primary={b.best}
                          />
                        )}
                      </td>
                    ))}
                  </tr>
                )}
              </tbody>
            </table>
          )}
        </section>

        {t.can_manage && draft && (
          <section className="card p-4">
            <h2 className="mb-2 font-semibold">Ajouter un article</h2>
            <AddonButton path={`${base}/lines`} page={page} label="Ajouter" ok="Article ajouté.">
              <label className="flex flex-1 flex-col text-xs text-muted">
                Libellé
                <input name="label" required className="input text-sm text-fg" />
              </label>
              <label className="flex flex-col text-xs text-muted">
                Quantité
                <input name="quantity" defaultValue="1" inputMode="decimal" className="input w-24 text-sm text-fg" />
              </label>
            </AddonButton>
          </section>
        )}
        {t.can_manage && (draft || open) && others.length > 0 && (
          <section className="card p-4">
            <h2 className="mb-2 font-semibold">Consulter un fournisseur</h2>
            <AddonButton path={`${base}/suppliers`} page={page} label="Ajouter" ok="Fournisseur consulté.">
              <select name="supplier" className="input w-72 text-sm" aria-label="Fournisseur">
                {others.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </AddonButton>
          </section>
        )}
        {t.can_manage && open && (
          <section className="card flex flex-col gap-3 p-4">
            <h2 className="font-semibold">Saisir une offre reçue</h2>
            {t.bids.map((b) => (
              <AddonButton
                key={b.id}
                path={`${base}/bids`}
                page={page}
                label={b.received ? "Corriger" : "Enregistrer"}
                fields={{ supplier: b.supplier_id }}
                ok="Offre enregistrée."
              >
                <span className="w-40 self-center text-sm font-medium">{b.supplier}</span>
                {t.lines.map((l) => (
                  <label key={l.id} className="flex flex-col text-xs text-muted">
                    {l.label}
                    <input
                      name={`price_${l.id}`}
                      defaultValue={b.prices[String(l.id)] ?? ""}
                      inputMode="decimal"
                      required
                      className="input w-28 text-sm text-fg"
                    />
                  </label>
                ))}
                <label className="flex flex-col text-xs text-muted">
                  Délai (j)
                  <input
                    name="lead_days"
                    defaultValue={b.lead_days ?? ""}
                    inputMode="numeric"
                    className="input w-16 text-sm text-fg"
                  />
                </label>
              </AddonButton>
            ))}
          </section>
        )}
      </div>
    </>
  );
}
