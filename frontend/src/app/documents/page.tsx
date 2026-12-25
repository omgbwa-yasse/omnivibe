import type { Metadata } from "next";
import Link from "next/link";
import { FileText } from "lucide-react";

import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { documentTemplates, letterhead, modulesFor, type LetterheadRow, type TemplateRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { LetterheadForm } from "./letterhead-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("documents.title") };
}

/** Module 121 — entity letterhead and document templates (A05–A08). */
export default async function DocumentsPage() {
  const { t } = await getT();
  let entityId: number;
  let head: LetterheadRow;
  let list: { templates: TemplateRow[]; can_edit: boolean };
  let withSign = false;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [head, list] = await Promise.all([letterhead(entity.id), documentTemplates(entity.id)]);
    // Add-on documents_sign: a way in to the signatures when it is installed.
    withSign = (await modulesFor(entity.id).catch(() => [])).some(
      (m) => m.name === "documents_sign" && m.enabled !== false,
    );
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("documents.title") }]}
        actions={
          withSign && (
            <Link href="/documents/signatures" className="btn-primary">
              <FileText className="size-4" aria-hidden /> Signatures électroniques
            </Link>
          )
        }
      />
      <div className="grid gap-6 p-4 lg:grid-cols-[1fr_1.4fr]">
        <section className="card p-4" aria-labelledby="head-title">
          <h2 id="head-title" className="mb-1 text-lg font-semibold">
            {t("documents.head.section")}
          </h2>
          <p className="mb-3 text-sm text-muted">{t("documents.head.help")}</p>
          {head.can_edit ? (
            <LetterheadForm entityId={entityId} head={head} />
          ) : (
            <dl className="text-sm">
              <dt className="font-medium">{t("documents.head.title")}</dt>
              <dd className="mb-2 whitespace-pre-line">{head.title || "—"}</dd>
              <dt className="font-medium">{t("documents.head.footer")}</dt>
              <dd className="whitespace-pre-line">{head.footer || "—"}</dd>
            </dl>
          )}
        </section>
        <section className="card p-4" aria-labelledby="tpl-title">
          <h2 id="tpl-title" className="mb-3 text-lg font-semibold">
            {t("documents.templates")}
          </h2>
          <ul className="divide-y divide-line">
            {list.templates.map((tpl) => (
              <li key={tpl.code} className="flex flex-wrap items-center gap-3 py-2">
                <FileText className="size-4 text-muted" aria-hidden />
                <span className="me-auto">
                  <span className="font-medium">{tpl.name}</span>{" "}
                  <span className="text-sm text-muted">· {t(`apps.${tpl.module}`, { defaultValue: tpl.module })}</span>
                </span>
                <Badge tone={tpl.customised ? "info" : "neutral"}>
                  {tpl.customised ? t("documents.customised") : t("documents.delivered")}
                </Badge>
                <a
                  href={`/documents/preview/${tpl.code}`}
                  target="_blank"
                  rel="noopener"
                  className="text-sm text-brand hover:underline"
                >
                  {t("documents.preview")}
                </a>
                {list.can_edit && (
                  <Link href={`/documents/${tpl.code}`} className="btn-secondary">
                    {t("documents.edit")}
                  </Link>
                )}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
