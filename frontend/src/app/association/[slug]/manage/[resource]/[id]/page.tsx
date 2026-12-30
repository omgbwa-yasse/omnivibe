import type { Metadata } from "next";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";

import { OperationForm } from "@/app/apps/operation-form";
import { RecordForm } from "@/app/apps/record-form";
import { Value } from "@/app/apps/value";
import { AssociationManageShell } from "@/components/association-manage-shell";
import { DialogSlot } from "@/components/dialog-slot";
import { ApiErrorState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { detail, list, listColumns, relationOptions, type Row } from "@/lib/apps";
import { actionLabel, appsText, paramLabel } from "@/lib/apps-text";
import {
  associationIdOf,
  manageSchema,
  parameterOptions,
  type ManagedResource,
  type ManageSchema,
} from "@/lib/association-manage";
import { ApiForbiddenError, ApiNotFoundError } from "@/lib/outlet";

type Options = Record<string, { value: string; label: string }[]>;

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Association management" : "Gestion de l’association" };
}

/** One record managed by a member: its details, the operations possible now, and its lines. */
export default async function ManageRecord({
  params,
}: {
  params: Promise<{ slug: string; resource: string; id: string }>;
}) {
  const { slug, resource, id } = await params;
  const associationId = associationIdOf(slug);
  if (!associationId || !/^\d+$/.test(id)) notFound();
  const { locale } = await getT();
  const en = locale === "en";
  const text = appsText(locale);
  const root = `/association/${slug}/manage`;
  const base = `${root}/${resource}`;
  const page = `${base}/${id}`;
  let s: ManageSchema, row: Row, options: Options, paramOptions: Options;
  let children: { meta: ManagedResource; fk: string; rows: Row[]; options: Options }[];
  try {
    s = await manageSchema(associationId);
    const found = s.resources.find((x) => x.slug === resource);
    if (!found) redirect(root);
    [row, options, paramOptions, children] = await Promise.all([
      detail(found.endpoint, id),
      relationOptions(found.fields, s.entity_id),
      parameterOptions(
        s,
        found.actions.flatMap((a) => a.params.map((p) => p.name)),
      ),
      Promise.all(
        found.children.flatMap((c) => {
          const meta = s.resources.find((x) => x.endpoint === c.endpoint);
          if (!meta) return [];
          return [
            Promise.all([
              list(c.endpoint, { [c.fk]: id, limit: 100, ordering: "id" }),
              relationOptions(
                meta.fields.filter((f) => f.name !== c.fk),
                s.entity_id,
              ),
            ]).then(([rows, opts]) => ({ meta, fk: c.fk, rows: rows.data, options: opts })),
          ];
        }),
      ),
    ]);
  } catch (error) {
    if (error instanceof ApiForbiddenError) redirect(`/association/${slug}`);
    if (error instanceof ApiNotFoundError) notFound();
    if (error instanceof Error && "digest" in error) throw error; // redirect() and notFound()
    return <ApiErrorState error={error} />;
  }
  const r = s.resources.find((x) => x.slug === resource)!;
  const status = r.fields.find((f) => f.field === "status");
  const current = status ? String(row[status.name] ?? "") : "";
  const actions = r.actions.filter((a) => !a.sources?.length || !current || a.sources.includes(current));
  const editable = r.fields.filter((f) => !f.create_only);
  const title = String(resource === "members" ? (row.contact_label ?? row._label) : (row._label ?? `#${row.id}`));
  return (
    <AssociationManageShell
      schema={s}
      slug={slug}
      area={r.area}
      resource={resource}
      en={en}
      crumb={[{ label: r.label_plural, href: base }, { label: title }]}
    >
      <div className="flex flex-wrap items-start gap-2" role="toolbar" aria-label={text.actions}>
        {actions.map((a) => {
          const label = actionLabel(a.name, locale, "associations");
          const form = (
            <OperationForm
              key={a.name}
              endpoint={r.endpoint}
              id={id}
              page={page}
              action={a}
              label={label}
              paramLabels={Object.fromEntries(a.params.map((p) => [p.name, paramLabel(p.name, locale)]))}
              paramOptions={paramOptions}
              text={text}
            />
          );
          return a.params.length === 0 && !a.free ? (
            form
          ) : (
            <DialogSlot key={a.name} label={`${label}…`} icon={false} tone="secondary">
              {form}
            </DialogSlot>
          );
        })}
        {editable.some((f) => f.writable) && (
          <span className="ms-auto">
            <DialogSlot label={text.edit} icon={false} tone="secondary">
              <RecordForm
                endpoint={r.endpoint}
                base={base}
                fields={editable}
                options={options}
                entityId={s.entity_id}
                id={id}
                values={row}
                stay
                text={text}
              />
            </DialogSlot>
          </span>
        )}
      </div>
      <section className="card p-6">
        <h1 className="mb-5 text-2xl font-semibold">{title}</h1>
        <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
          {editable
            .filter((f) => f.name !== "id")
            .map((f) => (
              <div key={f.name} className={`flex flex-col ${f.type === "textarea" ? "sm:col-span-2" : ""}`}>
                <dt className="text-xs text-muted">{f.label}</dt>
                <dd className="break-words">
                  <Value f={f} row={row} text={text} locale={locale} moduleBase={base} />
                </dd>
              </div>
            ))}
        </dl>
      </section>
      {children.map((c) => {
        const cols = listColumns(c.meta).filter((f) => f.name !== c.fk);
        return (
          <section key={c.meta.slug} className="card p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-semibold">
                {c.meta.label_plural} ({c.rows.length})
              </h2>
              {c.meta.fields.some((f) => f.writable && f.name !== c.fk) && (
                <DialogSlot label={text.new} tone="secondary">
                  <RecordForm
                    endpoint={c.meta.endpoint}
                    base={page}
                    fields={c.meta.fields}
                    options={c.options}
                    entityId={s.entity_id}
                    fixed={{ [c.fk]: id }}
                    stay
                    text={text}
                  />
                </DialogSlot>
              )}
            </div>
            {c.rows.length > 0 && (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="text-muted">
                    <tr>
                      <th scope="col" className="p-2 text-start font-medium">
                        #
                      </th>
                      {cols.map((f) => (
                        <th key={f.name} scope="col" className="p-2 text-start font-medium">
                          {f.label}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {c.rows.map((x) => (
                      <tr key={x.id} className="border-t border-line">
                        <td className="p-2">
                          <Link href={`${root}/${c.meta.slug}/${x.id}`} className="text-brand hover:underline">
                            {x._label ?? `#${x.id}`}
                          </Link>
                        </td>
                        {cols.map((f) => (
                          <td key={f.name} className="p-2">
                            <Value f={f} row={x} text={text} locale={locale} moduleBase={base} />
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        );
      })}
    </AssociationManageShell>
  );
}
