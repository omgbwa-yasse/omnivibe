import Link from "next/link";
import { Fragment } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown, CalendarDays, Columns3, IdCard, Layers, List, Plus } from "lucide-react";
import { notFound, redirect, unstable_rethrow } from "next/navigation";

import { ApiErrorState, ControlPanel, EmptyState, Pager } from "@/components/ui";
import { AssociationSwitcher } from "@/components/association-switcher";
import { getT } from "@/i18n/server";
import { menuResources } from "@/app/apps/menu-action";
import { ApiForbiddenError } from "@/lib/outlet";
import {
  list,
  listColumns,
  relationOptions,
  resourceOf,
  schema,
  searchField,
  type ModuleSchema,
  type Page,
  type Row,
} from "@/lib/apps";
import { appOf } from "@/lib/apps-catalog";
import { actionLabel, appsText } from "@/lib/apps-text";
import { NoEntity, currentEntity } from "@/lib/entity";
import { associationContext } from "@/lib/association-context";
import { inAssociation, type AssociationScope } from "@/lib/association-scope";

import { RecordForm } from "./record-form";
import { FormDialog } from "@/components/form-dialog";
import { ModuleAddons } from "@/components/module-addons";

import { StateSelect } from "./state-select";
import { Value } from "./value";
import { BulkBar, SelectAll, SelectRow } from "./bulk-bar";
import { KanbanBoard } from "./kanban";
import { CalendarView, calendarField, monthBounds } from "./calendar-view";

export type Search = Promise<{
  new?: string;
  page?: string;
  q?: string;
  state?: string;
  sort?: string;
  view?: string;
  group?: string;
  month?: string;
}>;
const PER_PAGE = 25;

const SIDE_EXIT = /cancel|reject|refus|lost|void|fail|annul|abandon|archiv/i;

function sortable(r: NonNullable<ReturnType<typeof resourceOf>>, sort: string): boolean {
  const name = sort.replace(/^-/, "");
  return Boolean(name) && r.fields.some((f) => f.name === name && f.sortable);
}

/** Fields a list can be grouped by: its choices and its links (  « Group by »). */
function groupable(r: NonNullable<ReturnType<typeof resourceOf>>) {
  return r.fields.filter((f) => f.type === "choice" || f.type === "relation");
}

/** List of one kind of record: search, filter by state, pages, and the creation form.
 *  `scope`: the add-on is opened inside one association (/association/<slug>/<add-on>). */
export async function ResourceList({
  module,
  resource,
  searchParams,
  scope,
}: {
  module: string;
  resource: string;
  searchParams: Search;
  scope?: AssociationScope;
}) {
  const {
    page: p,
    q = "",
    state = "",
    sort = "",
    view = "",
    group = "",
    month: monthParam,
    new: wantsNew,
  } = await searchParams;
  const app = scope ? scope.addon : appOf(module);
  if (!app) notFound();
  const { locale } = await getT();
  const text = appsText(locale);
  const page = Math.max(1, Number(p) || 1);
  const moduleBase = scope ? scope.base : `/apps/${module}`;
  const noRight = scope ? scope.home : "/member/association";
  const base = `${moduleBase}/${resource}`;
  let associationSchema: ModuleSchema | undefined;
  if (/^associations(?:_|$)/.test(module)) {
    try {
      associationSchema = await schema(module);
    } catch (error) {
      if (error instanceof ApiForbiddenError) redirect(noRight);
      return <ApiErrorState error={error} />;
    }
    if (!associationSchema.rights.manage) redirect(noRight);
  }

  const entity = scope ? { id: scope.entityId } : await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error={new NoEntity()} />;
  let multi = false;
  let kanban = false;
  let calendar = false;
  let calField: ReturnType<typeof calendarField>;
  let groupField: NonNullable<ReturnType<typeof resourceOf>>["fields"][number] | undefined;
  const bounds = monthBounds(monthParam);
  let sf: string | undefined;
  let s: ModuleSchema, r, rows: Page, options;
  let associationScope: Awaited<ReturnType<typeof associationContext>> | null = null;
  try {
    s = associationSchema ?? (await schema(module));
    if (scope) s = inAssociation(s, scope.associationId);
    r = resourceOf(s, resource);
    if (!r) notFound();
    if (r.association_filter && !scope) associationScope = await associationContext(entity.id);
    multi = r.fields.some((f) => f.searchable);
    kanban = view === "kanban" && Boolean(r.has_state);
    calField = calendarField(r.fields, r.calendar);
    calendar = view === "calendar" && Boolean(calField);
    //   « Group by »: a choice or a link of the list, the page holds up to 200 records sorted on it.
    groupField = !kanban && !calendar ? groupable(r).find((f) => f.name === group) : undefined;
    const wide = kanban || calendar || Boolean(groupField);
    sf = multi ? "" : searchField(r);
    const stateKey = r.fields.find((f) => f.field === "state" || f.field === "status")?.field ?? "state";
    rows = await list(r.endpoint, {
      entity: entity.id,
      ...((scope?.associationId ?? associationScope?.selectedId) && r.association_filter
        ? { [r.association_filter]: scope?.associationId ?? associationScope!.selectedId! }
        : {}),
      limit: wide ? 200 : PER_PAGE,
      offset: wide ? 0 : (page - 1) * PER_PAGE,
      ordering: calendar
        ? calField!.name
        : groupField
          ? `${groupField.name},${sortable(r, sort) ? sort : "-id"}`
          : sortable(r, sort)
            ? sort
            : "-id",
      [`${calField?.name}__gte`]: calendar ? bounds.from : undefined,
      [`${calField?.name}__lte`]: calendar
        ? calField!.type === "datetime"
          ? `${bounds.to}T23:59:59`
          : bounds.to
        : undefined,
      q: multi ? q : undefined,
      [stateKey]: r.has_state && !kanban ? state : undefined,
      [`${sf}__icontains`]: sf ? q : undefined,
    });
    options = s.rights.manage ? await relationOptions(r.fields, entity.id) : {};
  } catch (error) {
    unstable_rethrow(error);
    if (/^associations(?:_|$)/.test(module) && error instanceof ApiForbiddenError) redirect(noRight);
    return <ApiErrorState error={error} />;
  }
  if (/^associations(?:_|$)/.test(module) && !s.rights.manage) redirect(noRight);
  const cols = listColumns(r);
  const { main: mainResources, config } = await menuResources(s);
  // Inside an association there is no module menu: the tabs lead to every kind of record of the add-on.
  const configResources = scope ? [...mainResources, ...config] : config;
  const showConfigTabs = configResources.length > 1 && configResources.some((item) => item.slug === resource);
  const stateField = r.fields.find((f) => f.field === "state" || f.field === "status");
  const pages = Math.max(1, Math.ceil(rows.total / PER_PAGE));
  const query = (over: Record<string, string>) => {
    const u = new URLSearchParams();
    for (const [k, v] of Object.entries({ q, state, sort, view, group, ...over })) if (v) u.set(k, v);
    const str = u.toString();
    return str ? `${base}?${str}` : base;
  };
  const qs = (n: number) => query({ page: String(n) });
  const sortHref = (name: string) => query({ sort: sort === name ? `-${name}` : name, page: "" });
  const SortIcon = ({ name }: { name: string }) =>
    sort === name ? (
      <ArrowUp className="size-3.5" aria-hidden />
    ) : sort === `-${name}` ? (
      <ArrowDown className="size-3.5" aria-hidden />
    ) : (
      <ArrowUpDown className="size-3.5 opacity-40" aria-hidden />
    );
  const ariaSort = (name: string) => (sort === name ? "ascending" : sort === `-${name}` ? "descending" : undefined);
  const bulkActions = s.rights.operate
    ? r.actions
        .filter((a) => a.params.length === 0 && !a.free)
        .map((a) => ({ name: a.name, label: actionLabel(a.name, locale, module) }))
    : [];
  const filtered = Boolean(q || state);
  const groupKey = (x: Row) => String(groupField ? (x[groupField.name] ?? "") : "");
  const groupLabel = (x: Row) => {
    if (!groupField) return "";
    const v = x[groupField.name];
    if (v === null || v === undefined || v === "") return locale === "en" ? "None" : "Non renseigné";
    if (groupField.type === "choice") return groupField.choices?.find((c) => c.value === String(v))?.label ?? String(v);
    return String(x[`${groupField.field}_label`] ?? x[`${groupField.name}_label`] ?? v);
  };
  // Records only born from an action of their parent (no field to type): no « Create » (  create="0").
  const createButton = s.rights.manage && r.fields.some((f) => f.writable) && (
    <FormDialog
      autoOpen={wantsNew === "1"}
      label={
        <span className="inline-flex items-center gap-1.5 first-letter:uppercase">
          <Plus className="size-4" aria-hidden />
          <span className="max-sm:sr-only">{r.label}</span>
        </span>
      }
    >
      <RecordForm
        endpoint={r.endpoint}
        base={base}
        fields={r.fields}
        options={options}
        entityId={entity.id}
        fixed={scope && r.association_filter === "association_id" ? { association_id: String(scope.associationId) } : {}}
        text={text}
      />
    </FormDialog>
  );
  return (
    <>
      <ControlPanel
        favorites
        crumbs={[
          ...(scope?.crumbs ?? []),
          { label: locale === "en" ? app.en : app.fr, href: moduleBase },
          ...(r.label_plural === (locale === "en" ? app.en : app.fr) ? [] : [{ label: r.label_plural }]),
        ]}
        actions={
          <>
            {associationScope && (
              <AssociationSwitcher
                associations={associationScope.associations}
                selectedId={associationScope.selectedId}
              />
            )}
            {!scope && /^associations(?:_|$)/.test(module) && (
              <Link href="/member/association" className="btn-secondary whitespace-nowrap">
                <IdCard className="size-4" aria-hidden />
                {locale === "en" ? "Member space" : "Espace adhérent"}
              </Link>
            )}
            <ModuleAddons module={module} />
          </>
        }
      />
      <div className="flex flex-col gap-4 p-4">
        {scope && !r.association_filter && (
          <p className="text-sm text-muted">
            {locale === "en"
              ? "This list is shared by every association of the entity."
              : "Cette liste est commune à toutes les associations de l’entité."}
          </p>
        )}
        {showConfigTabs && (
          <nav
            className="flex gap-1 overflow-x-auto border-b border-line"
            aria-label={locale === "en" ? "Configuration sections" : "Sections de configuration"}
          >
            {configResources.map((item) => {
              const active = item.slug === resource;
              return (
                <Link
                  key={item.slug}
                  href={`${moduleBase}/${item.slug}`}
                  aria-current={active ? "page" : undefined}
                  className={`-mb-px shrink-0 border-b-2 px-3 py-2 text-sm font-medium ${
                    active
                      ? "border-brand text-brand"
                      : "border-transparent text-muted hover:border-line hover:text-fg"
                  }`}
                >
                  {item.label_plural}
                </Link>
              );
            })}
          </nav>
        )}
        <section className="flex min-w-0 flex-col gap-3">
          {/* One toolbar line (  control panel): create, state, search, export / bulk actions, then pager,
              grouping and view switch on the right. */}
          <div className="flex flex-wrap items-center gap-2">
            {createButton}
            <form className="flex min-w-0 items-center gap-2 max-sm:flex-1 sm:flex-wrap" role="search">
              {!kanban && stateField?.choices && (
                <StateSelect
                  label={stateField.label}
                  value={state}
                  options={[{ value: "", label: text.allStates }, ...stateField.choices].map((c) => ({
                    value: String(c.value),
                    label: c.label,
                  }))}
                />
              )}
              {(multi || sf) && (
                <input
                  name="q"
                  type="search"
                  defaultValue={q}
                  placeholder={multi ? text.searchAll : text.search}
                  aria-label={text.search}
                  className="input w-64 max-sm:min-w-0 max-sm:flex-1"
                />
              )}
              {kanban && state && <input type="hidden" name="state" value={state} />}
              {sort && <input type="hidden" name="sort" value={sort} />}
              {view && <input type="hidden" name="view" value={view} />}
              {/* Phones: Enter searches; the button gives its room to the field. */}
              <button className="btn-secondary max-sm:hidden">{text.search.replace("…", "")}</button>
              {(q || state) && (
                <Link href={base} className="btn-secondary">
                  {text.reset}
                </Link>
              )}
            </form>
            {!kanban && !calendar && rows.data.length > 0 && (
              <BulkBar
                inline
                endpoint={r.endpoint}
                page={base}
                actions={bulkActions}
                exportHref={`${base}/export?${new URLSearchParams(Object.entries({ q, state, ordering: sort }).filter(([, v]) => v))}`}
                text={text}
              />
            )}
            <span className="ms-auto flex items-center gap-3">
              {!kanban && !calendar && !groupField && (
                <Pager page={page} pages={pages} total={rows.total} perPage={PER_PAGE} href={qs} />
              )}
              {!kanban && !calendar && groupable(r).length > 0 && (
                <details className="relative">
                  <summary className="btn-secondary cursor-pointer list-none gap-1.5 [&::-webkit-details-marker]:hidden">
                    <Layers className="size-4" aria-hidden />
                    {groupField ? groupField.label : locale === "en" ? "Group by" : "Grouper par"}
                  </summary>
                  <ul className="absolute end-0 top-full z-[1040] mt-1 max-h-[60vh] w-56 overflow-y-auto rounded-md border border-line bg-surface p-1 shadow-lg">
                    {groupField && (
                      <li>
                        <Link
                          href={query({ group: "", page: "" })}
                          className="block rounded px-2 py-1.5 text-sm text-muted hover:bg-brand-subtle"
                        >
                          {locale === "en" ? "No grouping" : "Sans regroupement"}
                        </Link>
                      </li>
                    )}
                    {groupable(r).map((f) => (
                      <li key={f.name}>
                        <Link
                          href={query({ group: f.name, page: "" })}
                          className={`block rounded px-2 py-1.5 text-sm hover:bg-brand-subtle ${f === groupField ? "font-semibold text-brand" : ""}`}
                        >
                          {f.label}
                        </Link>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
              {((r.has_state && stateField?.choices) || calField) && (
                <span className="inline-flex rounded-md border border-line" role="group" aria-label="Vue">
                  <Link
                    href={query({ view: "", page: "" })}
                    aria-current={!kanban && !calendar ? "page" : undefined}
                    title={text.viewList}
                    className={`p-1.5 ${!kanban && !calendar ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
                  >
                    <List className="size-4" aria-hidden />
                    <span className="sr-only">{text.viewList}</span>
                  </Link>
                  {r.has_state && stateField?.choices && (
                    <Link
                      href={query({ view: "kanban", page: "", state: "" })}
                      aria-current={kanban ? "page" : undefined}
                      title={text.viewKanban}
                      className={`border-s border-line p-1.5 ${kanban ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
                    >
                      <Columns3 className="size-4" aria-hidden />
                      <span className="sr-only">{text.viewKanban}</span>
                    </Link>
                  )}
                  {calField && (
                    <Link
                      href={query({ view: "calendar", page: "", group: "" })}
                      aria-current={calendar ? "page" : undefined}
                      title={locale === "en" ? "Calendar" : "Calendrier"}
                      className={`border-s border-line p-1.5 ${calendar ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
                    >
                      <CalendarDays className="size-4" aria-hidden />
                      <span className="sr-only">{locale === "en" ? "Calendar" : "Calendrier"}</span>
                    </Link>
                  )}
                </span>
              )}
            </span>
          </div>
          {kanban && stateField?.choices && (
            <>
              <KanbanBoard
                columns={stateField.choices
                  .filter(
                    (c) => !SIDE_EXIT.test(c.value) || rows.data.some((x) => String(x[stateField.name]) === c.value),
                  )
                  .map((c) => ({ value: String(c.value), label: c.label }))}
                cards={rows.data.map((x) => ({
                  id: String(x.id),
                  label: String(x._label ?? `#${x.id}`),
                  status: String(x[stateField.name] ?? ""),
                  lines: cols
                    .filter((c) => c !== stateField)
                    .slice(0, 2)
                    .map((c) => {
                      const v = c.type === "relation" ? (x[`${c.field}_label`] ?? x[c.name]) : x[c.name];
                      const lbl = c.choices?.find((o) => o.value === String(v))?.label ?? v;
                      return lbl === null || lbl === undefined || lbl === "" ? "" : `${c.label} : ${String(lbl)}`;
                    })
                    .filter(Boolean),
                }))}
                moves={r.actions
                  .filter((a) => a.target && a.params.length === 0 && !a.free)
                  .map((a) => ({
                    name: a.name,
                    label: actionLabel(a.name, locale, module),
                    sources: a.sources ?? [],
                    target: a.target!,
                  }))}
                endpoint={r.endpoint}
                base={base}
                canMove={s.rights.operate}
                text={text}
              />
              {rows.total > 200 && <p className="text-sm text-muted">{text.kanbanCap}</p>}
            </>
          )}
          {calendar && calField && (
            <CalendarView
              rows={rows.data}
              field={calField}
              month={bounds.month}
              base={base}
              href={(m) => query({ month: m })}
              locale={locale}
            />
          )}
          {kanban || calendar ? null : rows.data.length === 0 ? (
            <EmptyState
              title={filtered ? text.emptyFiltered : text.empty}
              hint={filtered ? undefined : text.emptyHint}
              action={
                filtered ? (
                  <Link href={base} className="btn-secondary">
                    {text.reset}
                  </Link>
                ) : (
                  createButton || undefined
                )
              }
            />
          ) : (
            <div className="card overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-start text-muted">
                  <tr>
                    <th scope="col" className="w-8 p-2">
                      <SelectAll label={text.selectAll} />
                    </th>
                    <th scope="col" className="p-2 text-start font-medium first-letter:uppercase">
                      {r.label}
                    </th>
                    {cols.map((c) => (
                      <th
                        key={c.name}
                        scope="col"
                        className="p-2 text-start font-medium"
                        aria-sort={c.sortable ? ariaSort(c.name) : undefined}
                      >
                        {c.sortable ? (
                          <Link
                            href={sortHref(c.name)}
                            className="inline-flex items-center gap-1 hover:text-fg"
                            title={`${text.sortBy} ${c.label}`}
                          >
                            {c.label} <SortIcon name={c.name} />
                          </Link>
                        ) : (
                          c.label
                        )}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.data.map((row, i) => (
                    <Fragment key={row.id}>
                      {groupField && (i === 0 || groupKey(rows.data[i - 1]) !== groupKey(row)) && (
                        <tr className="border-t border-line bg-subtle">
                          <th colSpan={cols.length + 2} scope="rowgroup" className="p-2 text-start font-semibold">
                            {groupLabel(row)}{" "}
                            <span className="font-normal text-muted">
                              ({rows.data.filter((x) => groupKey(x) === groupKey(row)).length})
                            </span>
                          </th>
                        </tr>
                      )}
                      <tr className="border-t border-line hover:bg-brand-subtle/40">
                        <td className="p-2">
                          <SelectRow id={row.id} label={`${text.selectRow} ${row._label ?? row.id}`} />
                        </td>
                        <td className="p-2">
                          <Link href={`${base}/${row.id}`} className="font-medium text-brand hover:underline">
                            {row._label ?? `#${row.id}`}
                          </Link>
                        </td>
                        {cols.map((c) => (
                          <td key={c.name} className="p-2">
                            <Value f={c} row={row} text={text} locale={locale} module={module} moduleBase={moduleBase} />
                          </td>
                        ))}
                      </tr>
                    </Fragment>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
