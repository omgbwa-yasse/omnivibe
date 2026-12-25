import type { Metadata } from "next";

import { ArchiveReader, type ReaderData } from "@/components/archive-reader";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";

export const metadata: Metadata = { title: "Visionneuse" };

/** Add-on historical_archives_viewer: reading room staff read a unit's digitizations. */
export default async function StaffViewer({ params }: { params: Promise<{ unit: string }> }) {
  const { unit } = await params;
  let data: ReaderData;
  try {
    if (!/^\d+$/.test(unit)) throw new Error("Unité introuvable.");
    data = await request("GET", `/historical_archives_viewer/units/${unit}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Archives historiques", href: "/apps/historical_archives" },
          { label: "Visionneuse", href: "/historical-archives/viewer" },
          { label: data.unit.reference_code },
        ]}
      />
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-3 p-4">
        <h1 className="text-xl font-semibold">
          {data.unit.reference_code} · {data.unit.title}
        </h1>
        <ArchiveReader
          data={data}
          fileBase={`/historical-archives/viewer/${unit}/file`}
          unitBase="/historical-archives/viewer"
        />
      </div>
    </>
  );
}
