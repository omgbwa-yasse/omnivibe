import type { Metadata } from "next";

import { readShop } from "../actions";
import { ShopForm } from "./shop-form";

export const metadata: Metadata = { title: "Réservation en ligne" };

/** Add-on portal — public page of one offer (billetterie, rendez-vous, voyages…). */
export default async function ShopPage({ params }: { params: Promise<{ entity: string; offer: string }> }) {
  const { entity: raw, offer } = await params;
  const entity = Number(raw);
  const shop = await readShop(entity, offer);
  if (!shop) {
    return (
      <main className="mx-auto flex min-h-dvh max-w-md items-center p-5">
        <p role="alert" className="card w-full p-6 text-center">
          Cette page n&apos;est pas disponible.
        </p>
      </main>
    );
  }
  return (
    <main className="mx-auto flex min-h-dvh max-w-2xl flex-col gap-4 p-4">
      <header>
        <p className="text-sm text-muted">{shop.entity}</p>
        <h1 className="text-xl font-semibold">{shop.title}</h1>
      </header>
      <ShopForm entity={entity} shop={shop} currency={shop.currency} />
      <p className="text-xs text-muted">
        Paiement par mobile money. Votre choix est réservé 30 minutes, le temps de payer.
      </p>
    </main>
  );
}
