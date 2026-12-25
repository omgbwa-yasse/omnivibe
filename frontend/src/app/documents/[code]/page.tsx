import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { documentTemplates, type TemplateRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { TemplateForm } from "./template-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("documents.editTitle") };
}

/** A06 / A07 — edit the entity's version of a template, preview it, or go back to the delivered text. */
export default async function TemplatePage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const { t } = await getT();
  let entityId: number;
  let tpl: TemplateRow | undefined;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    tpl = (await documentTemplates(entity.id)).templates.find((x) => x.code === code);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  if (!tpl) notFound();
  return (
    <>
      <ControlPanel crumbs={[{ label: t("documents.title"), href: "/documents" }, { label: tpl.name }]} />
      <div className="mx-auto max-w-[900px] p-4">
        <TemplateForm entityId={entityId} tpl={tpl} />
      </div>
    </>
  );
}
