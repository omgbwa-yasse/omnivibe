import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Relances SMS et WhatsApp" };

type Row = {
  id: number;
  customer: string;
  level: number;
  amount: string;
  channel: string;
  phone: string;
  state: "sent" | "failed" | "no_phone";
  error: string;
  has_link: boolean;
};

const STATE = {
  sent: ["Envoyé", "text-success"],
  failed: ["En échec", "text-danger"],
  no_phone: ["Sans numéro", "text-warning"],
};

/** Add-on collections_sms: the reminders sent by SMS or WhatsApp, with their payment link. */
export default async function CollectionsSmsPage() {
  let data: { items: Row[]; failed: number };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    data = await request("GET", `/collections_sms/messages?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Recouvrement", href: "/apps/collections" },
          { label: "Relances SMS" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Relances SMS et WhatsApp</h1>
        <p className="text-sm text-muted">
          Les relances « SMS » partent au numéro du client, avec un lien de paiement mobile.
          {data.failed > 0 && <strong className="text-danger"> {data.failed} à revoir.</strong>}
        </p>
        {data.items.length === 0 && <p className="text-muted">Aucune relance envoyée.</p>}
        <ul className="flex flex-col gap-2">
          {data.items.map((r) => {
            const [label, cls] = STATE[r.state];
            return (
              <li key={r.id} className="card flex flex-col gap-1 p-3">
                <div className="flex flex-wrap items-baseline gap-2">
                  <span className="font-medium">{r.customer}</span>
                  <span className="text-sm text-muted">Niveau {r.level}</span>
                  <span className="text-sm">{Number(r.amount).toLocaleString("fr-FR")}</span>
                  <span className={`ml-auto text-sm ${cls}`}>{label}</span>
                </div>
                <span className="text-xs text-muted">
                  {r.channel === "whatsapp" ? "WhatsApp" : "SMS"}
                  {r.phone && ` · ${r.phone}`}
                  {r.has_link && " · lien de paiement"}
                </span>
                {r.state !== "sent" && (
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm text-danger">{r.error}</span>
                    <AddonButton
                      path={`/collections_sms/messages/${r.id}/retry`}
                      page="/collections/sms"
                      label="Renvoyer"
                    />
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      </div>
    </>
  );
}
