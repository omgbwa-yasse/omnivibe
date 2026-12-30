import Link from "next/link";
import { notFound, redirect, unstable_rethrow } from "next/navigation";

import { RecordAddons } from "@/components/module-addons";
import { PublicLink } from "@/components/public-link";
import { ApiErrorState, ControlPanel, StatButtons, StatusBar } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  detail,
  history,
  list,
  listColumns,
  relationOptions,
  resourceOf,
  schema,
  type HistoryEntry,
  type ModuleSchema,
  type Row,
} from "@/lib/apps";
import { appOf } from "@/lib/apps-catalog";
import { actionLabel, appsText, paramLabel } from "@/lib/apps-text";
import { NoEntity, currentEntity } from "@/lib/entity";
import { isAssociationAdminResource } from "@/lib/association-admin";
import { inAssociation, type AssociationScope } from "@/lib/association-scope";
import { thread, type Thread } from "@/lib/collab";
import { request, type Me } from "@/lib/api";

import { deleteRecord } from "./actions";
import { OperationForm } from "./operation-form";
import { RecordForm } from "./record-form";
import { Value } from "./value";
import { Chatter } from "./chatter";
import { FieldTabs } from "./field-tabs";
import { DialogSlot } from "@/components/dialog-slot";
import { ConfirmButton } from "@/components/confirm-button";

const SIDE_EXIT = /cancel|reject|refus|lost|void|fail|annul|abandon|archiv/i;

/** One record: its details, its operations, its child records and the edit form.
 *  `scope`: the record is opened inside one association and must belong to it. */
export async function RecordView({
  module,
  resource,
  id,
  scope,
}: {
  module: string;
  resource: string;
  id: string;
  scope?: AssociationScope;
}) {
  const app = scope ? scope.addon : appOf(module);
  if (!app) notFound();
  const { locale, t } = await getT();
  const text = appsText(locale);
  const moduleBase = scope ? scope.base : `/apps/${module}`;
  const base = `${moduleBase}/${resource}`;
  const pageUrl = `${base}/${id}`;
  const entity = scope ? { id: scope.entityId } : await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error={new NoEntity()} />;

  let s: ModuleSchema,
    r,
    row: Row,
    options,
    events: HistoryEntry[],
    collab: Thread | null,
    me: Me | null,
    extra: { label: string; href: string }[],
    children: { meta: NonNullable<ReturnType<typeof resourceOf>>; fk: string; label: string; rows: Row[] }[];
  try {
    s = await schema(module);
    if (scope) s = inAssociation(s, scope.associationId);
    r = resourceOf(s, resource);
    if (!r) notFound();
    [row, events, collab, me] = await Promise.all([
      detail(r.endpoint, id),
      history(r.endpoint, id).catch(() => []),
      thread(r.endpoint, id).catch(() => null),
      request<Me>("GET", "/auth/me").catch(() => null),
    ]);
    if (scope && r.association_filter && Number(row._association_id) !== scope.associationId) notFound();
    // Links added by add-ons (e.g. « Faire signer » on a contract), only those that apply to this record.
    extra = await request<{ data: { label: string; href: string }[] }>(
      "GET",
      `/record-links?module=${encodeURIComponent(module)}&resource=${encodeURIComponent(resource)}&id=${encodeURIComponent(id)}`,
    )
      .then((x) => x.data)
      .catch(() => []);
    options = s.rights.manage ? await relationOptions(r.fields, entity.id) : {};
    // Associations: the administrator sees the structure; daily records are managed in the portal.
    const lines = r.children
      .map((c) => ({ ...c, meta: s.resources.find((x) => x.endpoint === c.endpoint)! }))
      .filter((c) => isAssociationAdminResource(module, c.meta.slug));
    children = await Promise.all(
      lines.map(async ({ meta, ...c }) => {
        const page = await list(c.endpoint, { entity: entity.id, [c.fk]: id, limit: 100, ordering: "id" });
        return { meta, fk: c.fk, label: c.label, rows: page.data };
      }),
    );
    if (s.rights.manage) {
      for (const c of children)
        Object.assign(
          options,
          await relationOptions(
            c.meta.fields.filter((f) => f.name !== c.fk),
            entity.id,
          ),
        );
    }
  } catch (error) {
    unstable_rethrow(error);
    return <ApiErrorState error={error} />;
  }
  if (scope && !s.rights.manage) redirect(scope.home);
  const title = row._label ?? `#${row.id}`;
  // Status bar: the record's state field. Side exits (cancelled, rejected…) only show when reached.
  const statusField = r.fields.find(
    (f) => f.type === "choice" && /^(status|state|stage)$/.test(f.name) && (f.choices?.length ?? 0) > 1,
  );
  const statusValue = statusField ? String(row[statusField.name] ?? "") : "";
  const statusSteps = (statusField?.choices ?? []).filter((c) => c.value === statusValue || !SIDE_EXIT.test(c.value));
  //  : only the buttons possible at the current step (a transition lists the states it leaves from).
  const actions = r.actions.filter((a) => !a.sources?.length || !statusValue || a.sources.includes(statusValue));
  const params_ = (names: string[]) => Object.fromEntries(names.map((n) => [n, paramLabel(n, locale)]));
  return (
    <>
      <ControlPanel
        crumbs={[
          ...(scope?.crumbs ?? []),
          { label: locale === "en" ? app.en : app.fr, href: moduleBase },
          ...(r.label_plural === (locale === "en" ? app.en : app.fr) ? [] : [{ label: r.label_plural, href: base }]),
          { label: title },
        ]}
        actions={
          <>
            {module === "forms" && resource === "forms" && statusValue === "published" && row.slug ? (
              <PublicLink
                path={`/f/${encodeURIComponent(String(row.slug))}`}
                openLabel={locale === "en" ? "View form" : "Voir le formulaire"}
                en={locale === "en"}
              />
            ) : null}
            <RecordAddons module={module} resource={resource} id={String(id)} />
          </>
        }
      />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex min-w-0 flex-col gap-4">
          {(statusSteps.length > 1 || children.length > 0) && (
            <div className="flex flex-wrap items-start justify-between gap-3">
              {statusSteps.length > 1 ? <StatusBar steps={statusSteps} current={statusValue} /> : <span />}
              <StatButtons
                items={children.map((c) => ({
                  label: c.meta.label_plural,
                  count: c.rows.length,
                  href: `#children-${c.meta.slug}`,
                }))}
              />
            </div>
          )}
          {extra.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {extra.map((l) => (
                <Link key={l.href} href={l.href} className="btn-secondary">
                  {l.label}
                </Link>
              ))}
            </div>
          )}
          {(s.rights.manage || (actions.length > 0 && s.rights.operate)) && (
            <div className="flex flex-wrap items-start gap-2" role="toolbar" aria-label={text.actions}>
              {s.rights.operate &&
                actions.map((a) => {
                  const label = actionLabel(a.name, locale, module);
                  const form = (
                    <OperationForm
                      key={a.name}
                      endpoint={r.endpoint}
                      id={id}
                      page={pageUrl}
                      action={a}
                      label={label}
                      paramLabels={params_(a.params.map((p) => p.name))}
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
              {s.rights.manage && (
                <span className="ms-auto flex flex-wrap gap-2">
                  {r.fields.some((f) => f.writable) && (
                    <DialogSlot label={text.edit} icon={false} tone="secondary">
                      <RecordForm
                        endpoint={r.endpoint}
                        base={base}
                        fields={r.fields}
                        options={options}
                        entityId={entity.id}
                        id={id}
                        values={row}
                        fixed={
                          scope && r.association_filter === "association_id"
                            ? { association_id: String(scope.associationId) }
                            : {}
                        }
                        stay
                        text={text}
                      />
                    </DialogSlot>
                  )}
                  {r.deletable !== false && (
                    <form action={deleteRecord}>
                      <input type="hidden" name="__endpoint" value={r.endpoint} />
                      <input type="hidden" name="__id" value={id} />
                      <input type="hidden" name="__base" value={base} />
                      <ConfirmButton className="btn-secondary text-danger">{text.delete}</ConfirmButton>
                    </form>
                  )}
                </span>
              )}
            </div>
          )}
          <section className="card p-6" aria-labelledby="details">
            <header className="mb-5 flex flex-wrap items-baseline gap-x-3 gap-y-1">
              <h1 id="details" className="text-2xl font-semibold">
                {title}
              </h1>
              {typeof row.number === "string" && row.number && row.number !== title && (
                <span className="font-mono text-sm text-muted">{row.number}</span>
              )}
              {statusField && statusValue && (
                <span className="rounded-full bg-brand-subtle px-2.5 py-0.5 text-xs font-medium text-brand">
                  {statusField.choices?.find((c) => c.value === statusValue)?.label ?? statusValue}
                </span>
              )}
            </header>
            {(() => {
              const shown = r.fields.filter((f) => f.name !== "id" && f !== statusField);
              const grid = (fs: typeof shown) => (
                <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
                  {fs.map((f) => (
                    <div key={f.name} className={`flex flex-col ${f.type === "textarea" ? "sm:col-span-2" : ""}`}>
                      <dt className="text-xs text-muted">{f.label}</dt>
                      <dd className="break-words">
                        <Value f={f} row={row} text={text} locale={locale} module={module} moduleBase={moduleBase} />
                      </dd>
                    </div>
                  ))}
                </dl>
              );
              if (shown.length <= 12) return grid(shown);
              const main = shown.filter((f) => f.type !== "textarea" && f.type !== "json").slice(0, 12);
              const more = shown.filter((f) => !main.includes(f));
              return (
                <FieldTabs
                  tabs={[
                    { label: text.mainTab, content: grid(main) },
                    { label: text.moreTab, content: grid(more) },
                  ]}
                />
              );
            })()}
          </section>

          {children.length > 0 &&
            (() => {
              const childTabs = children.map((c) => {
                const cols = listColumns(c.meta).filter((f) => f.name !== c.fk);
                const content = (
                  <div key={c.meta.endpoint}>
                    {c.rows.length === 0 && <p className="text-sm text-muted">{t("common.nothingYet")}</p>}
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
                            {c.rows.map((cr) => (
                              <tr key={cr.id} className="border-t border-line">
                                <td className="p-2">
                                  <a
                                    href={`${moduleBase}/${c.meta.slug}/${cr.id}`}
                                    className="text-brand hover:underline"
                                  >
                                    {cr._label ?? `#${cr.id}`}
                                  </a>
                                </td>
                                {cols.map((f) => (
                                  <td key={f.name} className="p-2">
                                    <Value f={f} row={cr} text={text} locale={locale} module={module} moduleBase={moduleBase} />
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                    {s.rights.manage && c.meta.fields.some((f) => f.writable && f.name !== c.fk) && (
                      <div className="mt-3">
                        <DialogSlot label={`${text.new} — ${c.meta.label}`} tone="secondary">
                          <RecordForm
                            endpoint={c.meta.endpoint}
                            base={pageUrl}
                            fields={c.meta.fields}
                            options={options}
                            entityId={entity.id}
                            fixed={{ [c.fk]: id }}
                            stay
                            text={text}
                          />
                        </DialogSlot>
                      </div>
                    )}
                  </div>
                );
                return { id: `children-${c.meta.slug}`, label: `${c.meta.label_plural} (${c.rows.length})`, content };
              });
              return (
                <section className="card scroll-mt-4 p-4" aria-label={text.moreTab}>
                  <FieldTabs tabs={childTabs} />
                </section>
              );
            })()}
          <Chatter
            collab={collab}
            entityId={entity.id}
            meId={me?.id ?? 0}
            entries={events}
            fields={r.fields}
            endpoint={r.endpoint}
            id={id}
            page={pageUrl}
            canWrite={s.rights.view}
            text={text}
            locale={locale}
          />
        </div>
      </div>
    </>
  );
}
