import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { archivesChecklist, filingPlan, request, type EntityRow, type FilingNodeRow } from "@/lib/api";
import { currentEntity } from "@/lib/entity";
import { today } from "@/lib/labels";

import { FileForm } from "./file-form";

type Producers = { data: { id: number; name: string; code: string }[]; default_id: number | null };

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("archives.new") };
}

/** A03 — File a document. Only reachable once the archives are configured. */
export default async function NewDocumentPage({
  searchParams,
}: {
  searchParams: Promise<{ node?: string; folder?: string }>;
}) {
  const sp = await searchParams;
  const { t } = await getT();
  let producers: Producers = { data: [], default_id: null };
  let folder: { id: string; title: string; node_id: number; producer_id?: number | null } | null = null;
  let entity: EntityRow | null;
  let nodes: FilingNodeRow[] = [];
  let configured = false;
  try {
    entity = await currentEntity();
    if (entity) {
      const [plan, check, p] = await Promise.all([
        filingPlan(entity.id, true),
        archivesChecklist(entity.id),
        request<Producers>("GET", `/archives/producers?entity=${entity.id}`),
      ]);
      nodes = plan;
      producers = p;
      if (sp.folder) folder = await request("GET", `/archives/folders/${encodeURIComponent(sp.folder)}`);
      configured = check.complete;
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!entity) return <ApiErrorState error={t("errors.noEntity")} />;
  if (!configured) redirect("/archives/plan");
  return (
    <>
      <ControlPanel crumbs={[{ label: t("archives.title"), href: "/archives" }, { label: t("archives.new") }]} />
      <div className="p-4">
        <FileForm
          entityId={entity.id}
          nodes={nodes}
          today={today()}
          defaultNode={folder ? String(folder.node_id) : sp.node}
          folder={folder ? { id: folder.id, title: folder.title } : null}
          producers={producers.data}
          defaultProducer={folder?.producer_id ?? producers.default_id}
        />
      </div>
    </>
  );
}
