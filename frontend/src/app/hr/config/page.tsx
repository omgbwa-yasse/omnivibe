import type { Metadata } from "next";
import Link from "next/link";
import { Settings2, Trash2 } from "lucide-react";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { MobileFold } from "@/components/mobile-fold";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Unit, allRows, entityMembers, type UnitRow } from "@/lib/api";
import { currentEntity } from "@/lib/entity";
import { checklistItems, hrScopes, references, type RefRow } from "@/lib/hr";
import { formatDate } from "@/lib/labels";

import {
  checklistItem,
  deleteReference,
  installDefaults,
  saveReference,
  saveScope,
  toggleReference,
  updateReference,
} from "../actions";
import { HrTabs } from "../hr-tabs";
import { LISTS, refLists, type ListSpec } from "./lists";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("hr.tabs.config") };
}

type T = Awaited<ReturnType<typeof getT>>["t"];

/** §9 configuration screens: parameters (generic page), defaults, the 14 reference lists, HR scopes. */
export default async function HrConfigPage({ searchParams }: { searchParams: Promise<{ list?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  const isScopes = sp.list === "scopes";
  const spec = LISTS.find((l) => l.prefix === sp.list) ?? LISTS[0];

  let loaded;
  try {
    if (isScopes) {
      const [scopes, users, units] = await Promise.all([
        hrScopes(entity.id),
        entityMembers(entity.id).catch(() => []),
        allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")).catch(() => []),
      ]);
      loaded = { scopes, users, units, rows: [] as RefRow[], parents: {} as Record<string, RefRow[]> };
    } else {
      const parentLists = refLists(spec);
      const [rows, ...parentRows] = await Promise.all([
        references(entity.id, spec.prefix),
        ...parentLists.map((l) => references(entity.id, l).catch(() => [])),
      ]);
      const parents = Object.fromEntries(parentLists.map((l, i) => [l, parentRows[i]]));
      loaded = { rows, parents, scopes: [], users: [], units: [] };
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const { rows, parents, scopes, users, units } = loaded;
  const templates =
    spec.prefix === "checklist-templates" && !isScopes
      ? await Promise.all(rows.map(async (r) => ({ row: r, items: await checklistItems(r.id).catch(() => []) })))
      : [];

  const linkClass = (active: boolean) =>
    `rounded-md px-3 py-1 text-sm ${active ? "bg-brand-subtle font-medium text-brand" : "text-muted hover:text-fg"}`;

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("hr.title"), href: "/hr" }, { label: t("hr.tabs.config") }]}
        actions={
          <Link href="/settings/hr" className="btn-secondary">
            <Settings2 className="size-4" aria-hidden /> {t("hr.parameters")}
          </Link>
        }
      />
      <HrTabs current="/hr/config" />
      <div className="grid gap-4 p-4 md:grid-cols-[14rem_1fr]">
        <MobileFold below="md" label={t("hr.lists")}>
          <nav aria-label={t("hr.lists")} className="flex flex-col gap-0.5">
            {LISTS.map(({ prefix }) => (
              <Link
                key={prefix}
                href={`/hr/config?list=${prefix}`}
                aria-current={!isScopes && prefix === spec.prefix ? "page" : undefined}
                className={linkClass(!isScopes && prefix === spec.prefix)}
              >
                {t(`hr.lists_.${prefix}`)}
              </Link>
            ))}
            <Link
              href="/hr/config?list=scopes"
              aria-current={isScopes ? "page" : undefined}
              className={`mt-2 ${linkClass(isScopes)}`}
            >
              {t("hr.scopes")}
            </Link>
            <div className="mt-4">
              <SubmitForm action={installDefaults} label={t("hr.installDefaults")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
              </SubmitForm>
            </div>
          </nav>
        </MobileFold>

        {isScopes ? (
          <section aria-labelledby="scopes-title" className="card p-4">
            <h2 id="scopes-title" className="mb-1 text-lg font-semibold">
              {t("hr.scopes")}
            </h2>
            <p className="mb-3 text-sm text-muted">{t("hr.scopesHelp")}</p>
            {scopes.length === 0 && <p className="text-sm text-muted">{t("hr.nothing")}</p>}
            <ul className="divide-y divide-line text-sm">
              {scopes.map((s) => (
                <li key={s.id} className="py-1.5">
                  <span className="font-medium">{s.user}</span> → {s.unit}
                  {s.include_children && ` (${t("hr.withSubUnits")})`}
                  <span className="text-muted">
                    {" "}
                    {s.valid_from ? formatDate(s.valid_from, intl) : "…"} →{" "}
                    {s.valid_until ? formatDate(s.valid_until, intl) : "…"}
                  </span>
                </li>
              ))}
            </ul>
            <div className="mt-4">
              <SubmitForm action={saveScope} label={t("hr.add")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <Select
                  picker
                  name="user_id"
                  label={t("hr.fields.user")}
                  required
                  options={users.map((u) => ({ value: u.id, label: u.name }))}
                />
                <Select
                  name="unit_id"
                  label={t("hr.fields.unit")}
                  required
                  options={units.map((u) => ({ value: u.id, label: u.name }))}
                />
                <Field name="valid_from" type="date" label={t("hr.fields.startsOn")} />
                <Field name="valid_until" type="date" label={t("hr.fields.endsOn")} />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="include_children" defaultChecked /> {t("hr.withSubUnits")}
                </label>
              </SubmitForm>
            </div>
          </section>
        ) : (
          <section aria-labelledby="list-title" className="card p-4">
            <h2 id="list-title" className="mb-3 text-lg font-semibold">
              {t(`hr.lists_.${spec.prefix}`)}
            </h2>
            <RefTable spec={spec} rows={rows} parents={parents} t={t} currency={entity.currency} />
            {templates.length > 0 && (
              <div className="mt-4 flex flex-col gap-4">
                {templates.map(({ row, items }) => (
                  <div key={row.id} className="rounded border border-line p-3">
                    <h3 className="mb-2 font-medium">
                      {t("hr.checklistItems")} — {String(row.name)}
                    </h3>
                    <ul className="text-sm">
                      {items.map((it) => (
                        <li key={it.id} className="flex items-center gap-2 py-0.5">
                          <span className="flex-1">
                            {it.label} <span className="text-muted">(J+{it.due_days})</span>
                          </span>
                          <SubmitForm action={checklistItem} label={t("hr.delete")} tone="secondary">
                            <input type="hidden" name="template" value={row.id} />
                            <input type="hidden" name="remove" value={it.id} />
                          </SubmitForm>
                        </li>
                      ))}
                    </ul>
                    <SubmitForm action={checklistItem} label={t("hr.add")}>
                      <input type="hidden" name="template" value={row.id} />
                      <Field
                        name="label"
                        id={`label-${row.id}`}
                        label={t("hr.fields.label")}
                        required
                        className="w-72"
                      />
                      <Field
                        name="due_days"
                        id={`due-${row.id}`}
                        type="number"
                        label={t("hr.fields.dueDays")}
                        defaultValue="0"
                        className="w-28"
                      />
                    </SubmitForm>
                  </div>
                ))}
              </div>
            )}
            <div className="mt-4 border-t border-line pt-4">
              <h3 className="mb-2 font-medium">{t("hr.add")}</h3>
              <SubmitForm action={saveReference} label={t("hr.add")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <input type="hidden" name="prefix" value={spec.prefix} />
                <Inputs spec={spec} parents={parents} t={t} currency={entity.currency} />
              </SubmitForm>
            </div>
          </section>
        )}
      </div>
    </>
  );
}

function cell(v: unknown, t: T): string {
  if (v === true) return t("hr.yes");
  if (v === false) return t("hr.no");
  if (v === null || v === undefined || v === "") return "—";
  return String(v);
}

function RefTable({
  spec,
  rows,
  parents,
  t,
  currency,
}: {
  spec: ListSpec;
  rows: RefRow[];
  parents: Record<string, RefRow[]>;
  t: T;
  currency: string;
}) {
  if (rows.length === 0) return <p className="text-sm text-muted">{t("hr.nothing")}</p>;
  const refInputs = spec.inputs.filter((i) => i.kind === "ref");
  const nameOf = (list: string, id: unknown) => {
    const r = (parents[list] ?? []).find((x) => x.id === id);
    return r ? String(r.name ?? r.code) : undefined;
  };
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead className="text-left text-muted">
          <tr>
            {refInputs.map((i) => (
              <th key={i.name} className="p-1.5">
                {t(`hr.cols.${i.name}`)}
              </th>
            ))}
            {spec.columns.map((c) => (
              <th key={c} className="p-1.5">
                {t(`hr.cols.${c}`)}
              </th>
            ))}
            <th className="p-1.5" />
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {rows.map((r) => (
            <tr key={r.id}>
              {refInputs.map((i) => (
                <td key={i.name} className="p-1.5">
                  {i.kind === "ref" ? (nameOf(i.list, r[i.name]) ?? "—") : null}
                </td>
              ))}
              {spec.columns.map((c) => (
                <td key={c} className={`p-1.5 ${c === "code" ? "font-mono" : ""}`}>
                  {c === "kind" || c === "data_type" ? t(`hr.choices.${String(r[c])}`) : cell(r[c], t)}
                </td>
              ))}
              <td className="p-1.5 text-end whitespace-nowrap">
                {spec.editable && r.is_system !== true && (
                  <details className="relative inline-block text-start">
                    <summary className="btn-secondary inline-flex h-7 cursor-pointer text-xs">{t("hr.edit")}</summary>
                    <div className="absolute end-0 z-10 mt-1 w-[36rem] max-w-xl rounded border border-line bg-surface p-3 shadow">
                      <SubmitForm action={updateReference} label={t("hr.save")}>
                        <input type="hidden" name="prefix" value={spec.prefix} />
                        <input type="hidden" name="id" value={r.id} />
                        <Inputs spec={spec} parents={parents} t={t} currency={currency} values={r} />
                      </SubmitForm>
                    </div>
                  </details>
                )}{" "}
                {r.is_system === true && <Badge>{t("hr.system")}</Badge>}{" "}
                {r.is_active === false && <Badge>{t("hr.archived")}</Badge>}{" "}
                {spec.archivable && r.is_active !== undefined ? (
                  <form action={toggleReference} className="inline">
                    <input type="hidden" name="prefix" value={spec.prefix} />
                    <input type="hidden" name="id" value={r.id} />
                    <input type="hidden" name="active" value={String(r.is_active === false)} />
                    <ConfirmButton className="btn-secondary h-7 text-xs">
                      {t(r.is_active === false ? "hr.restore" : "hr.archive")}
                    </ConfirmButton>
                  </form>
                ) : (
                  r.is_system !== true && (
                    <form action={deleteReference} className="inline">
                      <input type="hidden" name="prefix" value={spec.prefix} />
                      <input type="hidden" name="id" value={r.id} />
                      <ConfirmButton className="btn-secondary h-7 text-xs" aria-label={t("hr.delete")}>
                        <Trash2 className="size-3.5" aria-hidden />
                      </ConfirmButton>
                    </form>
                  )
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Inputs of a list form; with `values`, prefilled for an edit (ids are suffixed to stay unique). */
function Inputs({
  spec,
  parents,
  t,
  currency,
  values,
}: {
  spec: ListSpec;
  parents: Record<string, RefRow[]>;
  t: T;
  currency: string;
  values?: RefRow;
}) {
  const sfx = values ? `-${values.id}` : "";
  const val = (n: string) => {
    const v = values?.[n];
    return v === null || v === undefined ? undefined : String(v);
  };
  return (
    <>
      {spec.inputs.map((input) => {
        const label = t(`hr.cols.${input.name}`);
        const id = `${input.name}${sfx}`;
        if (input.kind === "bool")
          return (
            <label key={input.name} className="flex items-center gap-2 text-sm">
              <input type="checkbox" name={`bool_${input.name}`} defaultChecked={values?.[input.name] === true} />{" "}
              {label}
            </label>
          );
        if (input.kind === "ref")
          return (
            <Select
              key={input.name}
              id={id}
              name={input.name}
              label={label}
              required={input.required}
              placeholder={input.required ? undefined : "—"}
              defaultValue={val(input.name)}
              options={(parents[input.list] ?? []).map((r) => ({
                value: r.id,
                label: String(r.name ?? r.code ?? r.id),
              }))}
            />
          );
        if (input.kind === "choice")
          return (
            <Select
              key={input.name}
              id={id}
              name={input.name}
              label={label}
              required={input.required}
              defaultValue={val(input.name)}
              options={input.options.map((o) => ({ value: o, label: t(`hr.choices.${o}`) }))}
            />
          );
        return (
          <Field
            key={input.name}
            id={id}
            name={input.name}
            type={input.kind}
            step={input.step}
            label={label}
            required={input.required}
            defaultValue={val(input.name) ?? (input.name === "currency" ? currency : undefined)}
            className="w-40"
          />
        );
      })}
    </>
  );
}
