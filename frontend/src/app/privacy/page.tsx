import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Unit, allRows, entityMembers, type Member, type UnitRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { STATUS_TONE, privacyRefs, processings, type PrivacyRefs, type ProcessingRow } from "@/lib/privacy";

import { PrivacyForm } from "./forms";
import { PrivacyTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("privacy.title") };
}

type Search = { status?: "draft" | "active" | "retired" };

/** F02 — record of processing activities (art. 30): owners see theirs, the DPO and readers see all. */
export default async function RegistryPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let refs: PrivacyRefs;
  let rows: ProcessingRow[];
  let units: UnitRow[] = [];
  let members: Member[] = [];
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await privacyRefs(entity.id);
    rows = (await processings(entity.id, sp.status)).data;
    if (refs.rights.manage)
      [units, members] = await Promise.all([
        allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")).catch(() => []),
        entityMembers(entity.id).catch(() => []),
      ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("privacy.title") }]}>
        {(r.report || r.manage) && (
          <a href="/privacy/registry-pdf" target="_blank" rel="noopener" className="btn-secondary h-8">
            {t("privacy.registryPdf")}
          </a>
        )}
      </ControlPanel>
      <PrivacyTabs current="registry" handle={r.handle || r.manage} manage={r.manage || r.report} />
      <div className="px-4 pt-4">
        {r.manage && (
          <div className="flex flex-wrap items-center gap-3">
            <PrivacyForm path="processings" label={t("privacy.newProcessing")} redirectTo="processings" primary>
              <input type="hidden" name="entity_id" value={entityId} />
              <Field id="np-name" name="name" required label={t("privacy.form.name")} />
              <Select
                id="np-basis"
                name="legal_basis"
                required
                label={t("privacy.form.legalBasis")}
                placeholder="—"
                options={refs.legal_bases.map((b) => ({ value: b, label: t(`privacy.basis.${b}`) }))}
              />
              <TextArea id="np-purpose" name="purpose" rows={3} label={t("privacy.form.purpose")} />
              <Select
                id="np-cats"
                name="category_ids"
                multiple
                label={t("privacy.form.categories")}
                hint={t("privacy.form.multiHint")}
                options={refs.categories
                  .filter((c) => c.is_active)
                  .map((c) => ({ value: c.id, label: c.sensitive ? `${c.label} ⚠` : c.label }))}
              />
              <Field id="np-retention" name="retention" label={t("privacy.form.retention")} />
              <Select
                id="np-unit"
                name="unit_id"
                label={t("privacy.form.unit")}
                placeholder="—"
                options={units.map((u) => ({ value: u.id, label: u.name }))}
              />
              <Select
                picker
                id="np-owner"
                name="owner_id"
                label={t("privacy.form.owner")}
                placeholder="—"
                options={members.map((m) => ({ value: m.id, label: m.name }))}
              />
            </PrivacyForm>
          </div>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <section className="flex flex-col gap-3">
          <nav
            aria-label={t("privacy.statusFilter")}
            className="flex w-fit gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {([undefined, "draft", "active", "retired"] as const).map((s) => (
              <Link key={s ?? "all"} href={s ? `/privacy?status=${s}` : "/privacy"} className={chip(sp.status === s)}>
                {t(`privacy.status.${s ?? "all"}`)}
              </Link>
            ))}
          </nav>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("privacy.noProcessing")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((p) => (
                <li key={p.id} className="flex flex-wrap items-start gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <Link href={`/privacy/processings/${p.id}`} className="font-medium text-brand hover:underline">
                      {p.number} · {p.name}
                    </Link>
                    <p className="text-sm text-muted">
                      {t(`privacy.basis.${p.legal_basis}`)}
                      {p.unit_name && ` · ${p.unit_name}`}
                      {p.owner_name && ` · ${p.owner_name}`}
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    {p.sensitive && <Badge tone="danger">{t("privacy.sensitive")}</Badge>}
                    {p.transfer && <Badge tone="info">{t("privacy.transfer")}</Badge>}
                    {p.next_review_on && (
                      <Badge tone={p.review_overdue ? "danger" : "neutral"}>
                        {t("privacy.reviewOn", { date: formatDate(p.next_review_on, intl) })}
                      </Badge>
                    )}
                    <Badge tone={STATUS_TONE[p.status]}>{t(`privacy.status.${p.status}`)}</Badge>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
