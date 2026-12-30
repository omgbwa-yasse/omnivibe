import type { Metadata } from "next";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";

import { RecordForm } from "@/app/apps/record-form";
import { StateSelect } from "@/app/apps/state-select";
import { Value } from "@/app/apps/value";
import { AssociationManageShell } from "@/components/association-manage-shell";
import { DialogSlot } from "@/components/dialog-slot";
import { ApiErrorState, EmptyState, Pager } from "@/components/ui";
import { getT } from "@/i18n/server";
import { list, listColumns, relationOptions, type Page } from "@/lib/apps";
import { appsText } from "@/lib/apps-text";
import { areaLabel, associationIdOf, manageSchema, type ManageSchema } from "@/lib/association-manage";
import { ApiForbiddenError } from "@/lib/outlet";

const PER_PAGE = 25;

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Association management" : "Gestion de l’association" };
}

/** One list managed by the members of the association: search, state filter, pages and creation. */
export default async function ManageList({
  params,
  searchParams,
}: {
  params: Promise<{ slug: string; resource: string }>;
  searchParams: Promise<{ q?: string; state?: string; page?: string }>;
}) {
  const { slug, resource } = await params;
  const { q = "", state = "", page: p } = await searchParams;
  const id = associationIdOf(slug);
  if (!id) notFound();
  const { locale } = await getT();
  const en = locale === "en";
  const text = appsText(locale);
  const page = Math.max(1, Number(p) || 1);
  let s: ManageSchema, rows: Page, options;
  try {
    s = await manageSchema(id);
    const found = s.resources.find((x) => x.slug === resource);
    if (!found) redirect(`/association/${slug}/manage`);
    [rows, options] = await Promise.all([
      list(found.endpoint, { q, status: state, limit: PER_PAGE, offset: (page - 1) * PER_PAGE, ordering: "-id" }),
      relationOptions(found.fields, s.entity_id),
    ]);
  } catch (error) {
    if (error instanceof ApiForbiddenError) redirect(`/association/${slug}`);
    if (error instanceof Error && "digest" in error) throw error; // redirect() and notFound()
    return <ApiErrorState error={error} />;
  }
  const r = s.resources.find((x) => x.slug === resource)!;
  const base = `/association/${slug}/manage/${resource}`;
  const status = r.fields.find((f) => f.field === "status" && f.choices);
  const cols = listColumns({ ...r, fields: r.fields.filter((f) => !f.create_only) });
  const query = (n: number) =>
    `${base}?${new URLSearchParams(Object.entries({ q, state, page: String(n) }).filter(([, v]) => v))}`;
  const create = r.fields.some((f) => f.writable) && !r.part_of && (
    <DialogSlot label={`${text.new} — ${r.label}`}>
      <RecordForm
        endpoint={r.endpoint}
        base={base}
        fields={r.fields}
        options={options}
        entityId={s.entity_id}
        text={text}
      />
    </DialogSlot>
  );
  return (
    <AssociationManageShell
      schema={s}
      slug={slug}
      area={r.area}
      resource={resource}
      en={en}
      crumb={[{ label: areaLabel(r.area, en) }]}
    >
      <div className="flex flex-wrap items-center gap-2">
        {create}
        <form role="search" className="flex min-w-0 flex-wrap items-center gap-2">
          {status && (
            <StateSelect
              label={status.label}
              value={state}
              options={[{ value: "", label: text.allStates }, ...status.choices!]}
            />
          )}
          <input
            name="q"
            type="search"
            defaultValue={q}
            placeholder={text.searchAll}
            aria-label={text.search}
            className="input w-64 max-sm:w-full"
          />
          {(q || state) && (
            <Link href={base} className="btn-secondary">
              {text.reset}
            </Link>
          )}
        </form>
        <span className="ms-auto">
          <Pager
            page={page}
            pages={Math.max(1, Math.ceil(rows.total / PER_PAGE))}
            total={rows.total}
            perPage={PER_PAGE}
            href={query}
          />
        </span>
      </div>
      {rows.data.length === 0 ? (
        <EmptyState title={q || state ? text.emptyFiltered : text.empty} />
      ) : (
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-muted">
              <tr>
                <th scope="col" className="p-2 text-start font-medium">
                  {r.label}
                </th>
                {cols.map((c) => (
                  <th key={c.name} scope="col" className="p-2 text-start font-medium">
                    {c.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.data.map((row) => (
                <tr key={row.id} className="border-t border-line hover:bg-brand-subtle/40">
                  <td className="p-2">
                    <Link href={`${base}/${row.id}`} className="font-medium text-brand hover:underline">
                      {row._label ?? `#${row.id}`}
                    </Link>
                  </td>
                  {cols.map((c) => (
                    <td key={c.name} className="p-2">
                      <Value f={c} row={row} text={text} locale={locale} moduleBase={base} />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AssociationManageShell>
  );
}
