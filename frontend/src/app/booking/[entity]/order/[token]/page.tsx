import type { Metadata } from "next";
import { CheckCircle2 } from "lucide-react";

import { payOrder, readOrder } from "../../actions";
import { Refresher } from "./refresher";

export const metadata: Metadata = { title: "Votre commande", robots: { index: false, follow: false } };

/** Add-on portal — the order: pay, then what was issued (ticket numbers, appointment). */
export default async function OrderPage({ params }: { params: Promise<{ entity: string; token: string }> }) {
  const { entity: raw, token } = await params;
  const entity = Number(raw);
  const od = await readOrder(entity, token);
  if (!od) {
    return (
      <main className="mx-auto flex min-h-dvh max-w-md items-center p-5">
        <p role="alert" className="card w-full p-6 text-center">
          Commande inconnue.
        </p>
      </main>
    );
  }
  const money = new Intl.NumberFormat("fr-FR", {
    style: "currency",
    currency: od.currency || "XAF",
    maximumFractionDigits: 0,
  });
  const until = new Date(od.expires_at).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-4 p-5">
      <section className="card flex flex-col gap-4 p-6" aria-labelledby="order-title">
        <header>
          <p className="text-sm text-muted">{od.entity}</p>
          <h1 id="order-title" className="text-lg font-semibold">
            {od.title}
            {od.quantity > 1 && ` × ${od.quantity}`}
          </h1>
          <p className="mt-2 text-3xl font-semibold tabular-nums">{money.format(Number(od.amount))}</p>
        </header>
        {od.status === "pending" && (
          <>
            <Refresher />
            <p className="text-sm">Votre choix est réservé jusqu&apos;à {until}.</p>
            <form action={payOrder}>
              <input type="hidden" name="entity" value={entity} />
              <input type="hidden" name="token" value={od.token} />
              <button type="submit" className="btn-primary w-full">
                Payer par mobile money
              </button>
            </form>
          </>
        )}
        {od.status === "paid" && (
          <div role="status" className="flex flex-col gap-2 rounded bg-green-50 p-4 text-green-900">
            <p className="flex items-center gap-2 font-medium">
              <CheckCircle2 className="size-5" aria-hidden /> C&apos;est confirmé.
            </p>
            <ul className="list-disc ps-5 text-sm">
              {od.records.map((r) => (
                <li key={r.id}>{r.label}</li>
              ))}
            </ul>
            <p className="text-xs">Une confirmation vous a été envoyée. Gardez cette page ou le message reçu.</p>
          </div>
        )}
        {od.status === "expired" && (
          <p role="status" className="rounded bg-canvas p-3 text-sm">
            Le délai de paiement est passé : votre choix a été libéré. Vous pouvez recommencer.
          </p>
        )}
        {od.status === "failed" && (
          <p role="alert" className="rounded bg-red-50 p-3 text-sm text-red-800">
            Votre paiement est bien reçu, mais : {od.message} Nous allons vous recontacter pour le remboursement.
          </p>
        )}
      </section>
    </main>
  );
}
