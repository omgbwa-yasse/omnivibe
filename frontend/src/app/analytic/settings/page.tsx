import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { axesOf, rulesOf, sectionsOf } from "@/lib/analytic";
import { currentEntity } from "@/lib/entity";

import { saveAxis, saveRule, saveSection, setActive } from "../actions";
import { ShareFields } from "../share-fields";
import { AnalyticTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("analytic.settings") };
}

/** Module 119 — axes (F01), sections (F02) and distribution rules (F03) of the chosen axis. */
export default async function AnalyticSettingsPage({ searchParams }: { searchParams: Promise<{ axis?: string }> }) {
  const sp = await searchParams;
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let axes, sections, rules;
  try {
    axes = await axesOf(entity.id, true);
    const code = sp.axis ?? axes.data.find((a) => a.is_active)?.code;
    [sections, rules] = await Promise.all([sectionsOf(entity.id, code, true), rulesOf(entity.id, code)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const admin = axes.can.includes("analytic.admin");
  const axis = axes.data.find((a) => a.code === sp.axis) ?? axes.data.find((a) => a.is_active);
  const active = sections.data.filter((s) => s.is_active);
  const nameOf = Object.fromEntries(sections.data.map((s) => [s.id, `${s.code} — ${s.name}`]));
  const depth = (id: string): number => {
    const s = sections.data.find((x) => x.id === id);
    return s?.parent_id ? 1 + depth(s.parent_id) : 0;
  };
  const toggle = (kind: string, id: string | number, isActive: boolean, label: string) =>
    admin && (
      <SubmitForm
        action={setActive}
        tone="secondary"
        inline
        confirm={isActive ? t("analytic.archiveConfirm", { name: label }) : false}
        label={isActive ? t("analytic.archive") : t("analytic.restore")}
      >
        <input type="hidden" name="kind" value={kind} />
        <input type="hidden" name="id" value={id} />
        <input type="hidden" name="active" value={isActive ? "false" : "true"} />
      </SubmitForm>
    );

  return (
    <>
      <ControlPanel crumbs={[{ label: t("analytic.title"), href: "/analytic" }, { label: t("analytic.settings") }]} />
      <AnalyticTabs current="settings" />
      <div className="flex flex-col gap-6 p-4">
        <section aria-labelledby="axes" className="flex flex-col gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <h2 id="axes" className="text-lg font-semibold">
              {t("analytic.axes")}
            </h2>
            {admin && (
              <SubmitForm action={saveAxis} label={t("analytic.newAxis")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <Field name="code" label={t("taxes.code")} required hint={t("analytic.codeHint")} />
                <Field name="label" label={t("accounting.name")} required />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="mandatory" /> {t("analytic.mandatory")}
                </label>
              </SubmitForm>
            )}
          </div>
          <ul className="flex flex-wrap gap-2">
            {axes.data.map((a) => (
              <li key={a.id} className="flex items-center gap-2">
                <Link
                  href={`/analytic/settings?axis=${a.code}`}
                  aria-current={a.code === axis?.code ? "page" : undefined}
                  className={a.code === axis?.code ? "btn-primary h-8" : "btn-secondary h-8"}
                >
                  {a.label} <span className="opacity-75">({a.sections})</span>
                </Link>
                {a.mandatory && <Badge tone="info">{t("analytic.mandatoryShort")}</Badge>}
                {!a.is_active && <Badge>{t("analytic.archived")}</Badge>}
              </li>
            ))}
          </ul>
        </section>

        {axis && (
          <div className="grid gap-6 lg:grid-cols-2">
            <section aria-labelledby="sections" className="card p-4">
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <h2 id="sections" className="text-lg font-semibold">
                  {t("analytic.sectionsOf", { axis: axis.label })}
                </h2>
                {admin && (
                  <div className="ms-auto flex gap-2">
                    <SubmitForm action={saveSection} label={t("analytic.newSection")}>
                      <input type="hidden" name="entity_id" value={entity.id} />
                      <input type="hidden" name="axis" value={axis.code} />
                      <Field name="code" label={t("taxes.code")} required hint={t("analytic.codeHint")} />
                      <Field name="name" label={t("accounting.name")} required />
                      <Select
                        name="parent_id"
                        label={t("analytic.parent")}
                        placeholder="—"
                        options={active.map((s) => ({ value: s.id, label: nameOf[s.id] }))}
                      />
                    </SubmitForm>
                    {toggle("axes", axis.id, axis.is_active, axis.label)}
                  </div>
                )}
              </div>
              {sections.data.length === 0 ? (
                <EmptyState title={t("analytic.noSection")} />
              ) : (
                <ul className="divide-y divide-line text-sm">
                  {sections.data.map((s) => (
                    <li
                      key={s.id}
                      className="flex flex-wrap items-center gap-2 py-2"
                      style={{ paddingInlineStart: `${depth(s.id) * 1.25}rem` }}
                    >
                      <span className={s.is_active ? "" : "text-muted line-through"}>{nameOf[s.id]}</span>
                      <span className="ms-auto flex gap-2">
                        {admin && s.is_active && (
                          <SubmitForm action={saveSection} tone="secondary" inline label={t("analytic.edit")}>
                            <input type="hidden" name="id" value={s.id} />
                            <Field name="name" label={t("accounting.name")} defaultValue={s.name} required />
                            <Select
                              name="parent_id"
                              label={t("analytic.parent")}
                              placeholder="—"
                              defaultValue={s.parent_id}
                              options={active
                                .filter((x) => x.id !== s.id)
                                .map((x) => ({ value: x.id, label: nameOf[x.id] }))}
                            />
                          </SubmitForm>
                        )}
                        {toggle("sections", s.id, s.is_active, s.name)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section aria-labelledby="rules" className="card p-4">
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <h2 id="rules" className="text-lg font-semibold">
                  {t("analytic.rules")}
                </h2>
                {admin && active.length > 0 && (
                  <div className="ms-auto">
                    <SubmitForm action={saveRule} label={t("analytic.newRule")}>
                      <input type="hidden" name="entity_id" value={entity.id} />
                      <input type="hidden" name="axis" value={axis.code} />
                      <Field name="name" label={t("accounting.name")} required />
                      <Field
                        name="account_prefix"
                        label={t("analytic.prefix")}
                        hint={t("analytic.prefixHint")}
                        required
                      />
                      <Field name="journal_code" label={t("analytic.journal")} hint={t("analytic.journalHint")} />
                      <Field name="starts_on" type="date" label={t("analytic.from")} />
                      <Field name="ends_on" type="date" label={t("analytic.to")} />
                      <ShareFields sections={active} legend={t("analytic.shares")} hint={t("analytic.sharesHint")} />
                    </SubmitForm>
                  </div>
                )}
              </div>
              <p className="mb-2 text-sm text-muted">{t("analytic.rulesHint")}</p>
              {rules.data.length === 0 ? (
                <EmptyState title={t("analytic.noRule")} />
              ) : (
                <ul className="divide-y divide-line text-sm">
                  {rules.data.map((r) => (
                    <li key={r.id} className="flex flex-col gap-1 py-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono">{r.account_prefix}…</span>
                        <span className={`font-medium ${r.is_active ? "" : "text-muted line-through"}`}>{r.name}</span>
                        {r.journal_code && <Badge>{r.journal_code}</Badge>}
                        {(r.starts_on || r.ends_on) && (
                          <span className="text-muted">
                            {r.starts_on ?? "…"} → {r.ends_on ?? "…"}
                          </span>
                        )}
                        <span className="ms-auto flex gap-2">
                          {admin && r.is_active && (
                            <SubmitForm action={saveRule} tone="secondary" inline label={t("analytic.edit")}>
                              <input type="hidden" name="id" value={r.id} />
                              <Field
                                name="account_prefix"
                                label={t("analytic.prefix")}
                                defaultValue={r.account_prefix}
                                required
                              />
                              <ShareFields
                                sections={active}
                                values={Object.fromEntries(
                                  r.shares.map((x) => [x.section_id, String(Number(x.percent))]),
                                )}
                                legend={t("analytic.shares")}
                                hint={t("analytic.sharesHint")}
                              />
                            </SubmitForm>
                          )}
                          {toggle("rules", r.id, r.is_active, r.name)}
                        </span>
                      </div>
                      <p className="text-muted">
                        {r.shares.map((x) => `${x.section} ${Number(x.percent)} %`).join(" · ")}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        )}
      </div>
    </>
  );
}
