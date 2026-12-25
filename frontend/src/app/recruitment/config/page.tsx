import type { Metadata } from "next";
import { DialogSlot } from "@/components/dialog-slot";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { config, lists, me, type Ref } from "@/lib/recruitment";

import { installDefaults, saveReference, saveSetting } from "../actions";
import { RecruitmentTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("recruitment.tabs.config") };
}

const SIMPLE = ["reasons", "sources", "rejections", "pools", "templates"] as const;

/** § 3 — configuration: checks C01–C06, parameters P01–P14, reference lists, pipelines, scorecards, templates. */
export default async function ConfigPage() {
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let cfg, home, l;
  try {
    [cfg, home, l] = await Promise.all([config(entity.id), me(entity.id), lists(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const sections = [...new Set(cfg.settings.map((x) => x.section))];
  const extra = (kind: string, x?: Ref) => {
    if (kind === "reasons")
      return (
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" name="replacement" defaultChecked={x?.replacement} /> {t("recruitment.replacement")}
        </label>
      );
    if (kind === "sources")
      return (
        <Field
          name="unit_cost"
          inputMode="decimal"
          label={t("recruitment.unitCost")}
          defaultValue={x?.unit_cost ?? ""}
          className="w-28"
        />
      );
    if (kind === "rejections")
      return (
        <Select
          name="side"
          label={t("recruitment.side")}
          defaultValue={x?.side ?? "company"}
          options={["company", "candidate"].map((v) => ({ value: v, label: t(`recruitment.sides.${v}`) }))}
        />
      );
    if (kind === "pools")
      return <Field name="description" label={t("recruitment.description")} defaultValue={x?.description ?? ""} />;
    if (kind === "templates")
      return (
        <>
          <Field
            name="subject"
            label={t("recruitment.subject")}
            defaultValue={x?.subject ?? ""}
            required
            className="w-full"
          />
          <TextArea
            name="body"
            label={t("recruitment.body")}
            defaultValue={x?.body ?? ""}
            required
            className="w-full"
          />
        </>
      );
    return null;
  };
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("recruitment.title"), href: "/recruitment" }, { label: t("recruitment.tabs.config") }]}
      />
      <RecruitmentTabs current="/recruitment/config" rights={home.rights} />
      <div className="space-y-4 p-4">
        <section className="card space-y-2 p-4" aria-labelledby="checks">
          <div className="flex flex-wrap items-center gap-3">
            <h2 id="checks" className="font-semibold">
              {t("recruitment.checks")}
            </h2>
            {cfg.admin && (
              <SubmitForm action={installDefaults} label={t("recruitment.installDefaults")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
              </SubmitForm>
            )}
          </div>
          <ul className="space-y-1 text-sm">
            {cfg.checks.map((c) => (
              <li key={c.code} className="flex flex-wrap items-center gap-2">
                <Badge tone={c.ok ? "success" : c.blocking ? "danger" : "warning"}>{c.code}</Badge>
                <span>{c.label}</span>
                {!c.ok && (
                  <span className="text-muted">
                    — {c.message}{" "}
                    {c.fix && (
                      <Link className="text-brand underline" href={c.fix}>
                        {t("recruitment.fix")}
                      </Link>
                    )}
                  </span>
                )}
              </li>
            ))}
          </ul>
          <p className="text-sm text-muted">
            {t("recruitment.nextNumbers", { r: cfg.next_requisition, o: cfg.next_opening })}
          </p>
        </section>

        {cfg.admin && (
          <section className="card space-y-3 p-4" aria-labelledby="params">
            <h2 id="params" className="font-semibold">
              {t("recruitment.parameters")}
            </h2>
            {sections.map((sec) => (
              <div key={sec} className="space-y-2">
                <h3 className="text-sm font-semibold text-muted">{t(`recruitment.sections.${sec}`)}</h3>
                {cfg.settings
                  .filter((x) => x.section === sec)
                  .map((x) => (
                    <DialogSlot key={x.key} label={"Modifier"} icon={false} tone="secondary">
                      <SubmitForm action={saveSetting} label={t("recruitment.save")} tone="secondary">
                        <input type="hidden" name="entity_id" value={entity.id} />
                        <input type="hidden" name="key" value={x.key} />
                        <input type="hidden" name="type" value={x.type} />
                        {x.type === "boolean" ? (
                          <label className="flex min-w-80 items-center gap-2 text-sm">
                            <input type="checkbox" name="value" defaultChecked={Boolean(x.value)} />
                            <span>
                              <span className="text-muted">{x.code}</span> {x.label}
                            </span>
                          </label>
                        ) : (
                          <Field
                            name="value"
                            label={`${x.code} ${x.label}`}
                            defaultValue={String(x.value ?? "")}
                            className="min-w-80"
                          />
                        )}
                      </SubmitForm>
                    </DialogSlot>
                  ))}
              </div>
            ))}
          </section>
        )}

        {cfg.reference && (
          <>
            {SIMPLE.map((kind) => (
              <section key={kind} className="card space-y-2 p-4" aria-labelledby={`ref-${kind}`}>
                <h2 id={`ref-${kind}`} className="font-semibold">
                  {t(`recruitment.refs.${kind}`)}
                </h2>
                <ul className="space-y-1">
                  {l[kind].map((x) => (
                    <li key={x.id}>
                      <details>
                        <summary className="cursor-pointer text-sm">
                          <span className="text-muted">{x.code}</span> {x.name}{" "}
                          {!x.is_active && <Badge tone="neutral">{t("recruitment.archived")}</Badge>}
                        </summary>
                        <DialogSlot label={"Modifier"} icon={false} tone="secondary">
                          <SubmitForm
                            action={saveReference}
                            label={t("recruitment.save")}
                            tone="secondary"
                            className="mt-1 flex flex-wrap items-end gap-3"
                          >
                            <input type="hidden" name="entity_id" value={entity.id} />
                            <input type="hidden" name="kind" value={kind} />
                            <input type="hidden" name="id" value={x.id} />
                            <input type="hidden" name="is_active_set" value="1" />
                            <Field name="name" label={t("recruitment.name")} defaultValue={x.name} required />
                            {extra(kind, x)}
                            <label className="flex items-center gap-2 text-sm">
                              <input type="checkbox" name="is_active" defaultChecked={x.is_active} />{" "}
                              {t("recruitment.active")}
                            </label>
                          </SubmitForm>
                        </DialogSlot>
                      </details>
                    </li>
                  ))}
                </ul>
                <SubmitForm action={saveReference} label={t("recruitment.add")} tone="secondary">
                  <input type="hidden" name="entity_id" value={entity.id} />
                  <input type="hidden" name="kind" value={kind} />
                  <Field name="code" label={t("recruitment.code")} required className="w-28" />
                  <Field name="name" label={t("recruitment.name")} required />
                  {extra(kind)}
                </SubmitForm>
              </section>
            ))}
            <section className="card space-y-2 p-4" aria-labelledby="ref-pipelines">
              <h2 id="ref-pipelines" className="font-semibold">
                {t("recruitment.refs.pipelines")}
              </h2>
              {l.pipelines.map((p) => (
                <p key={p.id} className="text-sm">
                  <strong>{p.name}</strong> :{" "}
                  {p.stages.map((st) => `${st.name} (${t(`recruitment.roles.${st.role}`)})`).join(" → ")}
                </p>
              ))}
              <SubmitForm action={saveReference} label={t("recruitment.add")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
                <input type="hidden" name="kind" value="pipelines" />
                <Field name="code" label={t("recruitment.code")} required className="w-28" />
                <Field name="name" label={t("recruitment.name")} required />
                <TextArea
                  name="stages"
                  label={t("recruitment.stagesLines")}
                  hint={t("recruitment.stagesHint")}
                  required
                  className="w-full"
                />
              </SubmitForm>
            </section>
            <section className="card space-y-2 p-4" aria-labelledby="ref-scorecards">
              <h2 id="ref-scorecards" className="font-semibold">
                {t("recruitment.refs.scorecards")}
              </h2>
              {l.scorecards.map((c) => (
                <p key={c.id} className="text-sm">
                  <strong>{c.name}</strong> : {c.criteria.map((x) => `${x.label} ×${x.weight}`).join(", ")}
                </p>
              ))}
              <SubmitForm action={saveReference} label={t("recruitment.add")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
                <input type="hidden" name="kind" value="scorecards" />
                <Field name="code" label={t("recruitment.code")} required className="w-28" />
                <Field name="name" label={t("recruitment.name")} required />
                <TextArea
                  name="criteria"
                  label={t("recruitment.criteriaLines")}
                  hint={t("recruitment.criteriaHint")}
                  required
                  className="w-full"
                />
              </SubmitForm>
            </section>
          </>
        )}
      </div>
    </>
  );
}
