import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { request } from "@/lib/api";

import { ScanUpload } from "./upload";

export const metadata: Metadata = { title: "Numérisation par lots" };

/** Add-on bulk_scanning: send scans to an open batch; separator sheets to print. */
export default async function ScanningPage() {
  let batches: { id: number; name: string; state: string }[];
  try {
    batches = (await request<{ data: { id: number; name: string; state: string }[] }>("GET", "/bulk_scanning/batches?limit=100")).data;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const open = batches.filter((b) => b.state === "open");
  return (
    <>
      <ControlPanel crumbs={[{ label: "Archivage", href: "/archives" }, { label: "Numérisation par lots" }]}>
        <Link href="/apps/bulk_scanning/batches" className="btn-secondary">
          Gérer les lots
        </Link>
        <a href="/archives/scanning/separator" className="btn-secondary" target="_blank" rel="noreferrer">
          Feuille de séparation
        </a>
      </ControlPanel>
      <div className="max-w-3xl p-4">
        {open.length ? (
          <ScanUpload batches={open} />
        ) : (
          <EmptyState title="Aucun lot ouvert" hint="Créez un lot : il indique la rubrique où classer les documents." />
        )}
      </div>
    </>
  );
}
