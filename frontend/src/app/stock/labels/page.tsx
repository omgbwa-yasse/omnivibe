import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { Ean13 } from "@/components/ean13";
import { PrintButton } from "@/components/print-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Étiquettes code-barres" };

type Item = { id: string; name: string; code: string; barcode: string; price: string; ean13: boolean };

/** Add-on stock_barcode: a printable sheet of barcode labels (A4, 3 columns). */
export default async function LabelsPage() {
  let items: Item[];
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    items = (await request<{ items: Item[] }>("GET", `/stock_barcode/labels?entity=${entity.id}`)).items;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <div className="print:hidden">
        <ControlPanel
          crumbs={[
            { label: "Applications", href: "/" },
            { label: "Stock", href: "/apps/stock" },
            { label: "Étiquettes" },
          ]}
        />
      </div>
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4 print:p-0">
        <div className="flex flex-wrap items-center gap-2 print:hidden">
          <h1 className="text-xl font-semibold">Étiquettes code-barres</h1>
          <div className="ml-auto flex flex-wrap gap-2">
            <AddonButton
              path="/stock_barcode/assign"
              page="/stock/labels"
              label="Créer les codes manquants"
              ok="Codes créés."
              fields={{ entity: entityId }}
            />
            <PrintButton />
          </div>
        </div>
        {items.length === 0 && <p className="text-muted">Aucun article avec un code-barres.</p>}
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 print:grid-cols-3 print:gap-0">
          {items.map((x) => (
            <div
              key={x.id}
              className="flex flex-col items-center gap-1 rounded border border-line bg-white p-2 text-center text-black break-inside-avoid print:rounded-none"
            >
              <span className="line-clamp-2 text-xs font-medium">{x.name}</span>
              <Ean13 code={x.barcode} />
              {Number(x.price) > 0 && <span className="text-xs">{Number(x.price).toLocaleString("fr-FR")}</span>}
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
