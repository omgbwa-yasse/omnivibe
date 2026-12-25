import type { Metadata } from "next";
import { FileCode2, Landmark } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Douane en ligne" };

type Sub = {
  status: "sent" | "registered" | "assessed" | "released" | "rejected" | "error";
  status_label: string;
  ref: string;
  customs_total: string | null;
  difference: string | null;
  release_number: string;
  reason: string;
  history: { at: string; status: string; note: string }[];
};
type Row = {
  id: number;
  shipment: string;
  customer: string;
  regime: string;
  status: string;
  status_label: string;
  total: string;
  lines: number;
  submission: Sub | null;
};

const TONE = {
  sent: "info",
  registered: "info",
  assessed: "warning",
  released: "success",
  rejected: "danger",
  error: "danger",
} as const;
const PAGE = "/freight/customs";

/** Add-on freight_customs_edi: declarations sent to Sydonia / GUCE and where they stand at customs. */
export default async function CustomsPage() {
  let data: { provider: string; office: string; items: Row[] };
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    data = await request("GET", `/freight_customs_edi/declarations?entity=${e.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) => `${Number(v).toLocaleString("fr-FR")} F`;
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Transit", href: "/apps/freight_forwarding" },
          { label: "Douane en ligne" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Landmark size={20} aria-hidden /> Douane en ligne
        </h1>
        <p className="text-sm text-muted">
          Bureau {data.office} ·{" "}
          {data.provider === "demo" ? "douane simulée (démonstration)" : data.provider === "guce" ? "GUCE" : "Sydonia"}.
          L&apos;état de chaque déclaration envoyée est relu toutes les 15 minutes.
        </p>
        {data.items.length === 0 && <p className="text-muted">Aucune déclaration en douane.</p>}
        <ul className="flex flex-col gap-2">
          {data.items.map((d) => {
            const sub = d.submission;
            return (
              <li key={d.id} className="card flex flex-col gap-2 p-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">Dossier {d.shipment}</span>
                  <span className="text-sm text-muted">
                    {d.customer} · {d.regime} · {d.lines} article(s) · {money(d.total)}
                  </span>
                  <span className="flex-1" />
                  {sub ? (
                    <Badge tone={TONE[sub.status]}>{sub.status_label}</Badge>
                  ) : (
                    <Badge tone="neutral">{d.status_label}</Badge>
                  )}
                </div>
                {sub && (
                  <div className="text-sm">
                    <p>
                      N° {sub.ref}
                      {sub.customs_total && ` · liquidée par la douane : ${money(sub.customs_total)}`}
                      {sub.difference && Number(sub.difference) !== 0 && (
                        <strong className="text-danger"> (écart de {money(sub.difference)} avec Omni)</strong>
                      )}
                      {sub.release_number && ` · bon à enlever ${sub.release_number}`}
                    </p>
                    {sub.reason && <p className="text-danger">Motif du rejet : {sub.reason}</p>}
                    <ol className="mt-1 text-xs text-muted">
                      {sub.history.map((h, i) => (
                        <li key={i}>
                          {when.format(new Date(h.at))} — {h.note || h.status}
                        </li>
                      ))}
                    </ol>
                  </div>
                )}
                <div className="flex flex-wrap items-center gap-2">
                  {d.status === "draft" && (!sub || sub.status === "rejected" || sub.status === "error") && (
                    <AddonButton
                      path={`/freight_customs_edi/declarations/${d.id}/send`}
                      page={PAGE}
                      label={sub ? "Renvoyer à la douane" : "Envoyer à la douane"}
                      ok="Déclaration enregistrée par la douane."
                      primary
                    />
                  )}
                  {sub && ["sent", "registered", "assessed"].includes(sub.status) && (
                    <AddonButton
                      path={`/freight_customs_edi/declarations/${d.id}/refresh`}
                      page={PAGE}
                      label="Relire l'état à la douane"
                      ok="État relu."
                    />
                  )}
                  <a href={`${PAGE}/${d.id}/xml`} className="inline-flex items-center gap-1 text-sm underline">
                    <FileCode2 size={14} aria-hidden /> Message XML
                  </a>
                </div>
              </li>
            );
          })}
        </ul>
      </div>
    </>
  );
}
