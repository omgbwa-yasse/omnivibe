import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Rappels des rendez-vous" };

type Row = {
  id: number;
  kind: "confirmation" | "reminder" | "cancellation";
  state: "sent" | "failed" | "no_phone";
  customer: string;
  service: string;
  start: string;
  phone: string;
  error: string;
};

const KIND = { confirmation: "Confirmation", reminder: "Rappel", cancellation: "Annulation" };
const STATE = {
  sent: ["Envoyé", "text-success"],
  failed: ["En échec", "text-danger"],
  no_phone: ["Sans numéro", "text-warning"],
};

/** Add-on appointments_sms: confirmations, reminders and cancellations sent to the customers. */
export default async function AppointmentsSmsPage() {
  let data: { items: Row[]; failed: number };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    data = await request("GET", `/appointments_sms/messages?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Rendez-vous", href: "/apps/appointments" },
          { label: "Rappels" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Rappels des rendez-vous</h1>
        <p className="text-sm text-muted">Confirmation à la réservation, rappel la veille, avis d&apos;annulation.</p>
        {data.items.length === 0 && <p className="text-muted">Aucun message envoyé.</p>}
        <ul className="flex flex-col gap-2">
          {data.items.map((m) => {
            const [label, cls] = STATE[m.state];
            const at = new Date(m.start);
            return (
              <li key={m.id} className="card flex flex-col gap-1 p-3">
                <div className="flex flex-wrap items-baseline gap-2">
                  <span className="font-medium">{m.customer}</span>
                  <span className="text-sm text-muted">{KIND[m.kind]}</span>
                  <span className={`ml-auto text-sm ${cls}`}>{label}</span>
                </div>
                <span className="text-xs text-muted">
                  {m.service} · {at.toLocaleDateString("fr-FR")}{" "}
                  {at.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}
                  {m.phone && ` · ${m.phone}`}
                </span>
                {m.error && <span className="text-sm text-danger">{m.error}</span>}
              </li>
            );
          })}
        </ul>
      </div>
    </>
  );
}
