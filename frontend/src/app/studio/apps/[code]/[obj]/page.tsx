import type { Metadata } from "next";
import Link from "next/link";
import { Plus } from "lucide-react";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { studioRecords, type StudioObject, type StudioRecordRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { RecordForm } from "./record-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("studio.title") };
}

/** Application generated for a Studio object: list, creation, edition. */
export default async function StudioAppPage({
  params,
  searchParams,
}: {
  params: Promise<{ code: string; obj: string }>;
  searchParams: Promise<{ record?: string; new?: string }>;
}) {
  const { code, obj } = await params;
  const sp = await searchParams;
  const { t } = await getT();
  let entityId: number;
  let object: StudioObject;
  let records: StudioRecordRow[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    ({ object, records } = await studioRecords(entity.id, code, obj));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const current = sp.record ? records.find((r) => String(r.id) === sp.record) : undefined;
  const columns = object.fields.filter((f) => f.show_in_list && !f.is_archived).slice(0, 5);
  const show = (v: unknown) =>
    Array.isArray(v) ? v.join(", ") : v === true ? "✓" : v === false ? "—" : String(v ?? "—");
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("studio.title"), href: `/studio/${code}` }, { label: object.name_plural || object.name }]}
        actions={
          object.can.includes("add") ? (
            <Link href={`/studio/apps/${code}/${obj}?new=1`} className="btn-primary">
              <Plus className="size-4" aria-hidden /> {t("common.new")}
            </Link>
          ) : undefined
        }
      />
      <div className="grid gap-4 p-4">
        {(sp.new || current) && (
          <section className="card p-4">
            <h2 className="mb-3 text-lg font-semibold">
              {current ? current.title : t("studio.newRecord", { name: object.name })}
            </h2>
            <RecordForm entityId={entityId} module={code} obj={object} record={current} />
          </section>
        )}
        <section className="card overflow-x-auto">
          {records.length === 0 ? (
            <EmptyState title={t("studio.noRecord")} />
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-muted">
                  <th className="px-3 py-2 text-start font-medium">{t("studio.number")}</th>
                  {columns.map((c) => (
                    <th key={c.code} className="px-3 py-2 text-start font-medium">
                      {c.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {records.map((r) => (
                  <tr key={r.id}>
                    <td className="px-3 py-2">
                      <Link href={`/studio/apps/${code}/${obj}?record=${r.id}`} className="text-brand hover:underline">
                        {r.number || `#${r.id}`}
                      </Link>
                    </td>
                    {columns.map((c) => (
                      <td key={c.code} className="px-3 py-2">
                        {show(r.data[c.code])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </>
  );
}
