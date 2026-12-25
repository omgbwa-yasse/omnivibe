import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { importJob, type ImportJobRow } from "@/lib/api";

import { MappingForm } from "./mapping-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("imports.mappingTitle") };
}

/** Steps 2 and 3 — match the columns, simulate, import. */
export default async function ImportJobPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t } = await getT();
  let job: ImportJobRow;
  try {
    job = await importJob(id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("imports.title"), href: "/imports" }, { label: `${job.label} — ${job.file_name}` }]}
      />
      <div className="p-4">
        <MappingForm job={job} />
      </div>
    </>
  );
}
