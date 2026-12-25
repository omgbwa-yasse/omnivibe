import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { NoEntity, currentEntity } from "@/lib/entity";

import { Scanner } from "./scanner";

export const metadata: Metadata = { title: "Scanner" };

/** Add-on stock_barcode: scan a product, then receipt, issue or count. */
export default async function ScanPage() {
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Applications", href: "/" }, { label: "Stock", href: "/apps/stock" }, { label: "Scanner" }]}
      />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-semibold">Scanner</h1>
          <Link href="/stock/labels" className="btn-secondary ml-auto">
            Étiquettes
          </Link>
        </div>
        <Scanner entity={entityId} />
      </div>
    </>
  );
}
