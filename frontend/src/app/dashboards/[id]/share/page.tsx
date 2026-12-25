import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { formatDate } from "@/lib/labels";

import { CreateLink } from "./create-link";

export const metadata: Metadata = { title: "Partager le tableau de bord" };

type Link = {
  id: number;
  label: string;
  hint: string;
  state: "active" | "expired" | "revoked";
  expires_at: string;
  views: number;
  last_viewed_at: string | null;
};
const STATE = { active: "Actif", expired: "Expiré", revoked: "Révoqué" };

/** Add-on dashboards_share: secret read-only links to a dashboard. */
export default async function SharePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let d: { data: Link[] };
  try {
    d = await request("GET", `/dashboards_share/dashboards/${id}/links`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/dashboards/${id}/share`;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Tableaux de bord", href: "/dashboards" },
          { label: "Tableau", href: `/dashboards/${id}` },
          { label: "Partager" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Partager en lecture seule</h1>
        <p className="text-sm text-muted">
          Le lien montre ce tableau de bord, sans compte, jusqu&apos;à sa date d&apos;expiration. Les chiffres sont
          calculés avec vos droits ; révoquez le lien à tout moment.
        </p>
        <section className="card p-4">
          <CreateLink id={id} />
        </section>
        <ul className="flex flex-col gap-2">
          {d.data.map((l) => (
            <li key={l.id} className="card flex flex-wrap items-center gap-x-3 gap-y-1 p-3 text-sm">
              <span className="flex-1 font-medium">
                {l.label || "Lien"} <span className="font-mono text-muted">…{l.hint}</span>
              </span>
              <span className={l.state === "active" ? "text-success" : "text-muted"}>{STATE[l.state]}</span>
              <span className="text-muted">
                jusqu&apos;au {formatDate(l.expires_at, "fr")} · {l.views} consultation(s)
              </span>
              {l.state === "active" && (
                <AddonButton path={`/dashboards_share/links/${l.id}`} page={page} label="Révoquer" ok="Lien révoqué." />
              )}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
