import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import {
  auditList,
  auditRefs,
  committeeMeetings,
  type AuditRefs,
  type AuditRow,
  type CommitteeMeetingRow,
} from "@/lib/internal-audit";
import { formatDate } from "@/lib/labels";

import { AuditForm } from "../forms";
import { AuditTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("internalAudit.tabs.committee") };
}

/** Add-on audit_committee — meetings, reports presented, minutes locked once the meeting is held. */
export default async function CommitteePage() {
  const { t, intl } = await getT();
  let refs: AuditRefs;
  let meetings: CommitteeMeetingRow[] = [];
  let audits: AuditRow[] = [];
  let entityId = 0;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await auditRefs(entity.id);
    if (refs.rights.report) {
      const [m, a] = await Promise.all([
        committeeMeetings(entity.id),
        auditList({ entity: entity.id, state: "all", status: "issued,closed" }),
      ]);
      meetings = m.data;
      audits = a.data;
    }
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  const auditOpts = audits.map((a) => ({ value: a.id, label: `${a.number} — ${a.title}` }));
  const fields = (m?: CommitteeMeetingRow) => (
    <>
      <input type="hidden" name="entity_id" value={entityId} />
      <div className="grid gap-3 sm:grid-cols-[10rem_1fr]">
        <Field name="date" type="date" required label={t("internalAudit.committee.date")} defaultValue={m?.date} />
        <Field name="title" required label={t("internalAudit.form.title")} defaultValue={m?.title} />
      </div>
      <TextArea name="attendees" label={t("internalAudit.committee.attendees")} defaultValue={m?.attendees} />
      <TextArea name="agenda" label={t("internalAudit.committee.agenda")} defaultValue={m?.agenda} />
      <Select
        name="audit_ids"
        multiple
        label={t("internalAudit.committee.reports")}
        options={auditOpts}
        defaultValue={m?.audits.map((a) => a.id) ?? []}
      />
    </>
  );
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("internalAudit.title"), href: "/internal-audit" },
          { label: t("internalAudit.tabs.committee") },
        ]}
      />
      <AuditTabs current="committee" plan={r.report} manage={r.manage} />
      {r.manage && (
        <div className="flex flex-wrap items-center gap-3 px-4 pt-4">
          <AuditForm path="committee" label={t("internalAudit.committee.new")} primary>
            {fields()}
          </AuditForm>
          <p className="text-sm text-muted">{t("internalAudit.committee.help")}</p>
        </div>
      )}
      <div className="flex flex-col gap-4 p-4">
        {!r.report ? (
          <EmptyState title={t("internalAudit.committee.noRight")} />
        ) : meetings.length === 0 ? (
          <EmptyState title={t("internalAudit.committee.empty")} />
        ) : (
          meetings.map((m) => (
            <section key={m.id} className="card flex flex-col gap-2 p-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{m.title}</span>
                <span className="text-sm text-muted">{formatDate(m.date, intl)}</span>
                <Badge tone={m.status === "held" ? "success" : "info"}>
                  {t(`internalAudit.committee.status.${m.status}`)}
                </Badge>
                {r.manage && m.status === "planned" && (
                  <span className="ms-auto flex gap-2">
                    <AuditForm path={`committee/${m.id}`} label={t("internalAudit.committee.edit")}>
                      {fields(m)}
                    </AuditForm>
                    <AuditForm path={`committee/${m.id}/hold`} label={t("internalAudit.committee.hold")} primary>
                      <TextArea name="minutes" required label={t("internalAudit.committee.minutes")} />
                      <TextArea name="decisions" label={t("internalAudit.committee.decisions")} />
                    </AuditForm>
                  </span>
                )}
              </div>
              {m.attendees && (
                <p className="text-sm">
                  <span className="text-muted">{t("internalAudit.committee.attendees")} : </span>
                  {m.attendees}
                </p>
              )}
              {m.agenda && <p className="text-sm whitespace-pre-line">{m.agenda}</p>}
              {m.audits.length > 0 && (
                <ul className="text-sm">
                  {m.audits.map((a) => (
                    <li key={a.id}>
                      <a href={`/internal-audit/${a.id}`} className="link">
                        {a.number} — {a.title}
                      </a>
                      {a.opinion && <span className="text-muted"> · {t(`internalAudit.opinion.${a.opinion}`)}</span>}
                    </li>
                  ))}
                </ul>
              )}
              {m.minutes && (
                <div className="rounded-md bg-surface-2 p-3 text-sm">
                  <p className="font-medium">{t("internalAudit.committee.minutes")}</p>
                  <p className="whitespace-pre-line">{m.minutes}</p>
                  {m.decisions && (
                    <>
                      <p className="mt-2 font-medium">{t("internalAudit.committee.decisions")}</p>
                      <p className="whitespace-pre-line">{m.decisions}</p>
                    </>
                  )}
                </div>
              )}
            </section>
          ))
        )}
      </div>
    </>
  );
}
