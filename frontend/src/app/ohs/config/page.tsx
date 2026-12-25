import type { Metadata } from "next";
import { DialogSlot } from "@/components/dialog-slot";
import Link from "next/link";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { config, me, references, type RefRow } from "@/lib/ohs";

import { installDefaults, saveReference, saveSetting, saveZone } from "../actions";
import { OhsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ohs.tabs.config") };
}

/** F14–F15 — configuration checks C01–C05, parameters P01–P13, sites and zones, reference lists. */
export default async function OhsConfigPage() {
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let cfg, mine, refs;
  try {
    [cfg, mine, refs] = await Promise.all([config(entity.id), me(entity.id), references(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const edit = cfg.reference;
  const base = (kind: string, code?: string) => (
    <>
      <input type="hidden" name="entity_id" value={entity.id} />
      <input type="hidden" name="kind" value={kind} />
      {code && <input type="hidden" name="code" value={code} />}
    </>
  );
  const list = (
    kind: string,
    title: string,
    rows: RefRow[],
    extra: (r?: RefRow) => React.ReactNode,
    detail: (r: RefRow) => string,
  ) => (
    <section aria-labelledby={`ref-${kind}`} className="card p-4">
      <h2 id={`ref-${kind}`} className="mb-2 text-lg font-semibold">
        {title}
      </h2>
      <ul className="divide-y divide-line text-sm">
        {rows.map((r) => (
          <li key={r.id} className="flex flex-wrap items-center gap-3 py-1.5">
            <span className="w-24 font-mono text-xs">{r.code}</span>
            <span className="font-medium">{r.name}</span>
            <span className="text-muted">{detail(r)}</span>
            {!r.is_active && <Badge tone="neutral">{t("ohs.archived")}</Badge>}
            {edit && (
              <span className="ml-auto">
                <DialogSlot label={t("ohs.edit")} icon={false} tone="secondary">
                  <SubmitForm action={saveReference} label={t("ohs.edit")} tone="secondary">
                    {base(kind, r.code)}
                    <Field name="name" label={t("ohs.name")} required defaultValue={r.name} />
                    {extra(r)}
                    <label className="flex items-center gap-2">
                      <input type="hidden" name="is_active" value="off" />
                      <input type="checkbox" name="is_active" value="on" defaultChecked={r.is_active} />{" "}
                      {t("ohs.active")}
                    </label>
                  </SubmitForm>
                </DialogSlot>
              </span>
            )}
          </li>
        ))}
      </ul>
      {edit && (
        <div className="mt-3">
          <SubmitForm action={saveReference} label={t("ohs.add")} tone="secondary">
            {base(kind)}
            <Field name="code" label={t("ohs.code")} required className="w-28" />
            <Field name="name" label={t("ohs.name")} required />
            {extra()}
          </SubmitForm>
        </div>
      )}
    </section>
  );
  return (
    <>
      <ControlPanel crumbs={[{ label: t("ohs.title"), href: "/ohs" }, { label: t("ohs.tabs.config") }]} />
      <OhsTabs current="/ohs/config" rights={mine.rights} />
      <div className="space-y-4 p-4">
        <section aria-labelledby="checks" className="card p-4">
          <h2 id="checks" className="mb-2 text-lg font-semibold">
            {t("ohs.checks")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {cfg.checks.map((c) => (
              <li key={c.code} className="flex flex-wrap items-center gap-2 py-1.5">
                <Badge tone={c.ok ? "success" : c.blocking ? "danger" : "warning"}>{c.code}</Badge>
                <span className="font-medium">{c.label}</span>
                {!c.ok && <span className="text-muted">{c.message}</span>}
                {!c.ok && c.fix && (
                  <Link className="ml-auto text-brand underline" href={c.fix}>
                    {t("ohs.fix")}
                  </Link>
                )}
              </li>
            ))}
          </ul>
          {cfg.admin && (
            <div className="mt-3">
              <SubmitForm action={installDefaults} label={t("ohs.installDefaults")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
              </SubmitForm>
            </div>
          )}
          <p className="mt-2 text-sm text-muted">{t("ohs.nextNumber", { n: cfg.next_incident })}</p>
        </section>

        {cfg.admin && (
          <section aria-labelledby="settings" className="card p-4">
            <h2 id="settings" className="mb-2 text-lg font-semibold">
              {t("ohs.parameters")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {cfg.settings.map((p) => (
                <li key={p.key} className="py-1.5">
                  <DialogSlot label={t("ohs.edit")} icon={false} tone="secondary">
                    <SubmitForm action={saveSetting} label={t("ohs.save")} tone="secondary" inline>
                      <input type="hidden" name="entity_id" value={entity.id} />
                      <input type="hidden" name="key" value={p.key} />
                      <input type="hidden" name="type" value={p.type} />
                      <span className="w-12 font-mono text-xs text-muted">{p.code}</span>
                      {p.type === "boolean" ? (
                        <label className="flex w-96 items-center gap-2">
                          <input type="checkbox" name="value" defaultChecked={Boolean(p.value)} /> {p.label}
                        </label>
                      ) : (
                        <Field
                          name="value"
                          label={p.label}
                          className="w-96"
                          defaultValue={String(p.value ?? "")}
                          id={`set-${p.code}`}
                        />
                      )}
                    </SubmitForm>
                  </DialogSlot>
                </li>
              ))}
            </ul>
          </section>
        )}

        <section aria-labelledby="sites" className="card p-4">
          <h2 id="sites" className="mb-2 text-lg font-semibold">
            {t("ohs.sites")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {refs.sites.map((s) => (
              <li key={s.id} className="py-2">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="w-24 font-mono text-xs">{s.code}</span>
                  <span className="font-medium">{s.name}</span>
                  <span className="text-muted">{s.address}</span>
                  {!s.is_active && <Badge tone="neutral">{t("ohs.archived")}</Badge>}
                  {edit && (
                    <span className="ml-auto flex gap-2">
                      <DialogSlot label={t("ohs.edit")} icon={false} tone="secondary">
                        <SubmitForm action={saveReference} label={t("ohs.edit")} tone="secondary">
                          {base("site", s.code)}
                          <Field name="name" label={t("ohs.name")} required defaultValue={s.name} />
                          <Field name="address" label={t("ohs.address")} defaultValue={s.address} />
                          <label className="flex items-center gap-2">
                            <input type="hidden" name="is_active" value="off" />
                            <input type="checkbox" name="is_active" value="on" defaultChecked={s.is_active} />{" "}
                            {t("ohs.active")}
                          </label>
                        </SubmitForm>
                      </DialogSlot>
                      <SubmitForm action={saveZone} label={t("ohs.addZone")} tone="secondary">
                        <input type="hidden" name="id" value={s.id} />
                        <Field name="code" label={t("ohs.code")} required className="w-28" />
                        <Field name="name" label={t("ohs.name")} required />
                      </SubmitForm>
                    </span>
                  )}
                </div>
                {s.zones.length > 0 && (
                  <p className="ms-28 text-muted">
                    {t("ohs.zones")} : {s.zones.map((z) => z.name).join(", ")}
                  </p>
                )}
              </li>
            ))}
          </ul>
          {edit && (
            <div className="mt-3">
              <SubmitForm action={saveReference} label={t("ohs.addSite")} tone="secondary">
                {base("site")}
                <Field name="code" label={t("ohs.code")} required className="w-28" />
                <Field name="name" label={t("ohs.name")} required />
                <Field name="address" label={t("ohs.address")} />
              </SubmitForm>
            </div>
          )}
        </section>

        {list(
          "category",
          t("ohs.categories"),
          refs.categories,
          () => null,
          () => "",
        )}
        {list(
          "ppe",
          t("ohs.ppeCatalog"),
          refs.ppe,
          (r) => (
            <>
              <Field name="category" label={t("ohs.category")} defaultValue={r?.category ?? ""} />
              <Field name="standard" label={t("ohs.standard")} defaultValue={r?.standard ?? ""} />
              <Field
                name="sizes"
                label={t("ohs.sizes")}
                defaultValue={(r?.sizes ?? []).join(", ")}
                hint={t("ohs.commaHint")}
              />
              <Field
                name="renewal_months"
                label={t("ohs.renewalMonths")}
                type="number"
                min={0}
                defaultValue={r?.renewal_months ?? 0}
                className="w-28"
              />
            </>
          ),
          (r) =>
            [r.category, r.standard, r.renewal_months ? t("ohs.everyMonths", { n: r.renewal_months }) : ""]
              .filter(Boolean)
              .join(" · "),
        )}
        {list(
          "template",
          t("ohs.checklists"),
          refs.templates,
          (r) => (
            <Field
              name="items"
              label={t("ohs.checklistItems")}
              defaultValue={(r?.items ?? []).map((i) => i.label).join(", ")}
              hint={t("ohs.commaHint")}
              required={!r}
              className="w-96"
            />
          ),
          (r) => t("ohs.pointsN", { n: r.items?.length ?? 0 }),
        )}
        {list(
          "permit_type",
          t("ohs.permitTypes"),
          refs.permit_types,
          (r) => (
            <>
              <Field
                name="qualifications"
                label={t("ohs.requiredQualifications")}
                defaultValue={(r?.qualifications ?? []).join(", ")}
                hint={t("ohs.qualificationsHint")}
              />
              <Field
                name="checklist"
                label={t("ohs.precautions")}
                defaultValue={(r?.checklist ?? []).join(", ")}
                hint={t("ohs.commaHint")}
                className="w-96"
              />
              <Field
                name="max_hours"
                label={t("ohs.maxHours")}
                type="number"
                min={0}
                defaultValue={r?.max_hours ?? 0}
                className="w-28"
              />
            </>
          ),
          (r) =>
            [(r.qualifications ?? []).join(", "), t("ohs.precautionsN", { n: r.checklist?.length ?? 0 })]
              .filter(Boolean)
              .join(" · "),
        )}
      </div>
    </>
  );
}
