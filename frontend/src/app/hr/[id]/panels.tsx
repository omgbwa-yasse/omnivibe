import { Download, Trash2 } from "lucide-react";

import { Field, Select } from "@/components/form";
import { ActionButtons } from "@/components/action-buttons";
import { SubmitForm } from "@/components/submit-form";
import { Badge } from "@/components/ui";
import { getT } from "@/i18n/server";
import { contractDetail, hrFile, references, type EmployeeOverview, type EmployeeRow } from "@/lib/hr";
import { formatDate } from "@/lib/labels";

import {
  createAmendment,
  createMovement,
  deleteDocument,
  endActing,
  removeFamilyRow,
  saveDependent,
  saveEmergencyContact,
  startActing,
  hrTransition,
  suspendContract,
  uploadDocument,
} from "../actions";
import { ConfirmButton } from "@/components/confirm-button";

type Opt = { value: string | number; label: string };
const opt = (rows: { id: string; name?: string; code?: string }[]): Opt[] =>
  rows.map((x) => ({ value: x.id, label: x.name ?? x.code ?? "" }));
const today = () => new Date().toISOString().slice(0, 10);

/** Transition button group of a row (docs/05-etats.md); the API refuses what is not allowed. */
async function Transition({
  kind,
  id,
  actions,
  withReason,
}: {
  kind: string;
  id: string;
  actions: string[];
  withReason?: boolean;
}) {
  const { t } = await getT();
  if (actions.length === 0) return null;
  return (
    <ActionButtons
      action={hrTransition}
      hidden={{ kind, id, date: today() }}
      choices={actions.map((a) => ({
        value: a,
        label: t(`hr.actions.${a.replace(/-(\w)/g, (_, c: string) => c.toUpperCase())}`),
      }))}
      reasonLabel={withReason ? t("hr.fields.reason") : undefined}
      reasonId={`reason-${id}`}
    />
  );
}

/** F07 / F08 — amendments and suspensions of the contract in force. */
export async function CurrentContract({ e, o, entityId }: { e: EmployeeRow; o: EmployeeOverview; entityId: number }) {
  if (!o.current_contract_id) return null;
  const { t, intl } = await getT();
  const [c, reasons] = await Promise.all([
    contractDetail(o.current_contract_id),
    references(entityId, "suspension-reasons").catch(() => []),
  ]);
  const d = (v: string | null) => (v ? formatDate(v, intl) : "—");
  const canEdit = e.allowed_actions.includes("add_contract") || e.allowed_actions.includes("update");
  const AMENDMENT_ACTIONS: Record<string, string[]> = {
    draft: ["approve", "sign", "cancel"],
    approved: ["sign", "cancel"],
  };
  return (
    <section aria-labelledby="current" className="card p-4">
      <h2 id="current" className="mb-2 flex items-center gap-2 text-lg font-semibold">
        {t("hr.currentContract")} <span className="font-mono text-sm">{c.number}</span>
        <a href={hrFile(`hr/contracts/${c.id}/pdf`)} className="btn-secondary h-7 text-xs">
          <Download className="size-3.5" aria-hidden /> PDF
        </a>
      </h2>

      <h3 className="mt-3 font-medium">{t("hr.amendments")}</h3>
      {c.amendments.length === 0 && <p className="text-sm text-muted">{t("hr.nothing")}</p>}
      <ul className="divide-y divide-line">
        {c.amendments.map((a) => (
          <li key={a.id} className="flex flex-wrap items-center gap-3 py-1.5 text-sm">
            <span className="font-mono">{a.number}</span>
            <span>{t(`hr.amendmentKind.${a.kind}`)}</span>
            <span className="text-muted">{d(a.effective_on)}</span>
            <Badge>{t(`hr.amendmentStatus.${a.status}`)}</Badge>
            <Transition kind="amendments" id={a.id} actions={AMENDMENT_ACTIONS[a.status] ?? []} />
          </li>
        ))}
      </ul>
      {canEdit && (
        <div className="mt-3">
          <SubmitForm
            tone="secondary"
            action={createAmendment}
            label={t("hr.newAmendment")}
            className="mt-2 grid gap-3 sm:grid-cols-3"
          >
            <input type="hidden" name="contract_id" value={c.id} />
            <Select
              name="kind"
              label={t("hr.fields.kind")}
              required
              options={["salary", "grade", "hours", "extension", "other"].map((k) => ({
                value: k,
                label: t(`hr.amendmentKind.${k}`),
              }))}
            />
            <Field name="effective_on" type="date" label={t("hr.fields.effectiveOn")} required />
            <Field name="base_salary" type="number" step="0.01" label={t("hr.fields.salary")} />
            <Field name="category" label={t("hr.fields.category")} />
            <Field name="step" label={t("hr.fields.step")} />
            <Field name="weekly_hours" type="number" step="0.5" label={t("hr.fields.hours")} />
            <Field name="ends_on" type="date" label={t("hr.fields.endsOn")} />
            <Field name="note" label={t("hr.fields.note")} className="sm:col-span-2" />
          </SubmitForm>
        </div>
      )}

      <h3 className="mt-4 font-medium">{t("hr.suspensions")}</h3>
      {c.suspensions.length === 0 && <p className="text-sm text-muted">{t("hr.nothing")}</p>}
      <ul className="divide-y divide-line">
        {c.suspensions.map((s) => (
          <li key={s.id} className="flex flex-wrap items-center gap-3 py-1.5 text-sm">
            <span>{s.reason_name}</span>
            <span className="text-muted">
              {d(s.starts_on)} → {d(s.ended_on ?? s.planned_end)}
            </span>
            {!s.ended_on && <Transition kind="suspensions" id={s.id} actions={["resume"]} />}
          </li>
        ))}
      </ul>
      {canEdit && e.status !== "suspended" && (
        <div className="mt-3">
          <SubmitForm
            tone="secondary"
            action={suspendContract}
            label={t("hr.suspend")}
            className="mt-2 grid gap-3 sm:grid-cols-3"
          >
            <input type="hidden" name="contract_id" value={c.id} />
            <Select name="reason_id" label={t("hr.fields.reason")} required options={opt(reasons)} />
            <Field name="starts_on" type="date" label={t("hr.fields.startsOn")} required />
            <Field name="planned_end" type="date" label={t("hr.fields.endsOn")} />
            <Field name="note" label={t("hr.fields.note")} className="sm:col-span-3" />
          </SubmitForm>
        </div>
      )}
    </section>
  );
}

/** F11 — career movements and their transitions; F14 exit transitions. */
export async function Career({
  e,
  o,
  units,
  jobs,
}: {
  e: EmployeeRow;
  o: EmployeeOverview;
  units: Opt[];
  jobs: Opt[];
}) {
  const { t, intl } = await getT();
  const MOVE: Record<string, string[]> = {
    draft: ["cancel"],
    submitted: ["approve", "reject", "cancel"],
    approved: ["cancel"],
  };
  const EXIT: Record<string, string[]> = {
    draft: ["notify", "cancel"],
    notified: ["approve", "cancel"],
    approved: ["cancel"],
  };
  return (
    <>
      <ul className="divide-y divide-line text-sm">
        {o.movements.map((m) => (
          <li key={m.id} className="flex flex-wrap items-center gap-3 py-1.5">
            <span className="text-muted">{formatDate(m.effective_on, intl)}</span>
            <span>{t(`hr.movementKind.${m.kind}`)}</span>
            <Badge>{t(`hr.movementStatus.${m.status}`)}</Badge>
            <Transition
              kind="movements"
              id={m.id}
              actions={MOVE[m.status] ?? []}
              withReason={m.status === "submitted"}
            />
          </li>
        ))}
        {o.exits.map((x) => (
          <li key={x.id} className="flex flex-wrap items-center gap-3 py-1.5">
            <span className="text-muted">{x.effective_on ? formatDate(x.effective_on, intl) : "—"}</span>
            <span>
              {t("hr.exit")} : {x.reason_name}
            </span>
            <Badge>{t(`hr.exitStatus.${x.status}`)}</Badge>
            <Transition kind="exits" id={x.id} actions={EXIT[x.status] ?? []} withReason />
            {x.status === "effective" && (
              <a href={hrFile(`hr/exits/${x.id}/certificate`)} className="btn-secondary h-7 text-xs">
                <Download className="size-3.5" aria-hidden /> {t("hr.certificate")}
              </a>
            )}
          </li>
        ))}
      </ul>
      {e.allowed_actions.includes("add_movement") && (
        <div className="mt-3">
          <SubmitForm
            tone="secondary"
            action={createMovement}
            label={t("hr.newMovement")}
            className="mt-2 grid gap-3 sm:grid-cols-3"
          >
            <input type="hidden" name="employee_id" value={e.id} />
            <Select
              name="kind"
              label={t("hr.fields.kind")}
              required
              options={["transfer", "promotion", "regrading", "step_change", "position_change", "secondment"].map(
                (k) => ({
                  value: k,
                  label: t(`hr.movementKind.${k}`),
                }),
              )}
            />
            <Field name="effective_on" type="date" label={t("hr.fields.effectiveOn")} required />
            <Field name="ends_on" type="date" label={t("hr.fields.endsOn")} />
            <Select name="unit_id" label={t("hr.fields.unit")} placeholder="—" options={units} />
            <Select name="job_id" label={t("hr.fields.job")} placeholder="—" options={jobs} />
            <Field name="base_salary" type="number" step="0.01" label={t("hr.fields.salary")} />
            <Field name="category" label={t("hr.fields.category")} />
            <Field name="step" label={t("hr.fields.step")} />
            <Field name="reason" label={t("hr.fields.reason")} />
          </SubmitForm>
        </div>
      )}
    </>
  );
}

/** F16 — documents: list, download, delete, upload (T12). */
export async function Documents({ e, o, entityId }: { e: EmployeeRow; o: EmployeeOverview; entityId: number }) {
  const { t, intl } = await getT();
  const manage = e.allowed_actions.includes("manage_documents");
  const types = manage ? await references(entityId, "document-types").catch(() => []) : [];
  return (
    <section aria-labelledby="documents" className="card p-4">
      <h2 id="documents" className="mb-2 flex items-center gap-2 text-lg font-semibold">
        {t("hr.documents")}
        <a href={hrFile(`hr/employees/${e.id}/attestation`)} className="btn-secondary h-7 text-xs">
          <Download className="size-3.5" aria-hidden /> {t("hr.attestation")}
        </a>
      </h2>
      {o.documents.length === 0 && <p className="text-sm text-muted">{t("hr.nothing")}</p>}
      <ul className="divide-y divide-line text-sm">
        {o.documents.map((doc) => (
          <li key={doc.id} className="flex flex-wrap items-center gap-3 py-1.5">
            <span className="font-medium">{doc.document_type_name}</span>
            <a href={hrFile(`hr/documents/${doc.id}/download`)} className="text-brand hover:underline">
              {doc.original_name}
            </a>
            {doc.expires_on && (
              <span className="text-muted">
                {t("hr.expires")} {formatDate(doc.expires_on, intl)}
              </span>
            )}
            {doc.expired && <Badge tone="danger">{t("hr.expired")}</Badge>}
            {manage && (
              <form action={deleteDocument}>
                <input type="hidden" name="id" value={doc.id} />
                <ConfirmButton className="btn-secondary h-7 text-xs" aria-label={t("hr.delete")}>
                  <Trash2 className="size-3.5" aria-hidden />
                </ConfirmButton>
              </form>
            )}
          </li>
        ))}
      </ul>
      {o.missing_documents.length > 0 && (
        <p className="mt-2 text-sm text-danger-text">
          {t("hr.missing")} : {o.missing_documents.map((m) => (typeof m === "string" ? m : m.name)).join(", ")}
        </p>
      )}
      {manage && (
        <div className="mt-3">
          <SubmitForm
            tone="secondary"
            action={uploadDocument}
            label={t("hr.addDocument")}
            className="mt-2 grid gap-3 sm:grid-cols-3"
          >
            <input type="hidden" name="employee_id" value={e.id} />
            <Select name="document_type_id" label={t("hr.fields.documentType")} required options={opt(types)} />
            <Field name="file" type="file" label={t("hr.fields.file")} required />
            <Field name="reference" label={t("hr.fields.reference")} />
            <Field name="issued_on" type="date" label={t("hr.fields.issuedOn")} />
            <Field name="expires_on" type="date" label={t("hr.fields.expiresOn")} />
          </SubmitForm>
        </div>
      )}
    </section>
  );
}

/** F04 — dependants (sensitive: shown only with the right) and emergency contacts. */
export async function Family({ e, o }: { e: EmployeeRow; o: EmployeeOverview }) {
  const { t, intl } = await getT();
  const edit = e.allowed_actions.includes("update");
  const Remove = ({ kind, id }: { kind: "dependent" | "contact"; id: string }) =>
    edit ? (
      <form action={removeFamilyRow}>
        <input type="hidden" name="employee_id" value={e.id} />
        <input type="hidden" name="kind" value={kind} />
        <input type="hidden" name="id" value={id} />
        <ConfirmButton className="btn-secondary h-7 text-xs" aria-label={t("hr.delete")}>
          <Trash2 className="size-3.5" aria-hidden />
        </ConfirmButton>
      </form>
    ) : null;
  return (
    <section aria-labelledby="family" className="card p-4">
      <h2 id="family" className="mb-2 text-lg font-semibold">
        {t("hr.family")}
      </h2>
      {o.dependents === null ? (
        <p className="text-sm text-muted">{t("hr.sensitiveHidden")}</p>
      ) : (
        <>
          {o.dependents.length === 0 && <p className="text-sm text-muted">{t("hr.nothing")}</p>}
          <ul className="divide-y divide-line text-sm">
            {o.dependents.map((dep) => (
              <li key={dep.id} className="flex flex-wrap items-center gap-3 py-1.5">
                <span className="font-medium">
                  {dep.last_name} {dep.first_names}
                </span>
                <span>{t(`hr.relation.${dep.relation}`)}</span>
                {dep.birth_date && <span className="text-muted">{formatDate(dep.birth_date, intl)}</span>}
                {dep.in_school && <Badge>{t("hr.cols.in_school")}</Badge>}
                {dep.disabled && <Badge>{t("hr.cols.disabled")}</Badge>}
                <Remove kind="dependent" id={dep.id} />
              </li>
            ))}
          </ul>
          {edit && (
            <div className="mt-3">
              <SubmitForm
                tone="secondary"
                action={saveDependent}
                label={t("hr.addDependent")}
                className="mt-2 grid gap-3 sm:grid-cols-3"
              >
                <input type="hidden" name="employee_id" value={e.id} />
                <Select
                  name="relation"
                  label={t("hr.fields.relation")}
                  required
                  options={["spouse", "child", "other"].map((r) => ({ value: r, label: t(`hr.relation.${r}`) }))}
                />
                <Field name="last_name" label={t("hr.fields.lastName")} required />
                <Field name="first_names" label={t("hr.fields.firstNames")} />
                <Select
                  name="sex"
                  label={t("hr.fields.sex")}
                  placeholder="—"
                  options={[
                    { value: "M", label: t("hr.sex.M") },
                    { value: "F", label: t("hr.sex.F") },
                  ]}
                />
                <Field name="birth_date" type="date" label={t("hr.fields.birthDate")} />
                <Field name="dependent_from" type="date" label={t("hr.fields.startsOn")} />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="in_school" /> {t("hr.cols.in_school")}
                </label>
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="disabled" /> {t("hr.cols.disabled")}
                </label>
              </SubmitForm>
            </div>
          )}
        </>
      )}

      <h3 className="mt-4 font-medium">{t("hr.emergencyContacts")}</h3>
      <ul className="divide-y divide-line text-sm">
        {o.emergency_contacts.map((c) => (
          <li key={c.id} className="flex flex-wrap items-center gap-3 py-1.5">
            <span className="font-medium">{c.name}</span>
            <span>{c.relation}</span>
            <a href={`tel:${c.phone}`} className="text-brand">
              {c.phone}
            </a>
            <Remove kind="contact" id={c.id} />
          </li>
        ))}
      </ul>
      {edit && (
        <SubmitForm action={saveEmergencyContact} label={t("hr.add")} className="mt-2 flex flex-wrap items-end gap-3">
          <input type="hidden" name="employee_id" value={e.id} />
          <Field name="name" id="ec-name" label={t("hr.fields.name")} required />
          <Field name="relation" id="ec-relation" label={t("hr.fields.relation")} />
          <Field name="phone" id="ec-phone" type="tel" label={t("hr.fields.phone")} required />
        </SubmitForm>
      )}
    </section>
  );
}

/** F12 — assignments: primary, acting (interim), secondment. */
export async function Assignments({ e, o, positions }: { e: EmployeeRow; o: EmployeeOverview; positions: Opt[] }) {
  const { t, intl } = await getT();
  const d = (v: string | null) => (v ? formatDate(v, intl) : "…");
  const manage = e.allowed_actions.includes("add_movement");
  return (
    <section aria-labelledby="assignments" className="card p-4">
      <h2 id="assignments" className="mb-2 text-lg font-semibold">
        {t("hr.assignments")}
      </h2>
      {o.assignments.length === 0 && <p className="text-sm text-muted">{t("hr.nothing")}</p>}
      <ul className="divide-y divide-line text-sm">
        {o.assignments.map((a) => (
          <li key={a.id} className="flex flex-wrap items-center gap-3 py-1.5">
            <Badge tone={a.kind === "acting" ? "info" : "neutral"}>{t(`hr.assignmentKind.${a.kind}`)}</Badge>
            <span>
              {a.unit_name}
              {a.position_title && ` — ${a.position_title}`}
              {a.job_name && ` — ${a.job_name}`}
            </span>
            <span className="text-muted">
              {d(a.starts_on)} → {d(a.ends_on)}
            </span>
            {manage && a.kind === "acting" && !a.ends_on && (
              <SubmitForm
                action={endActing}
                label={t("hr.endActing")}
                tone="secondary"
                className="flex items-end gap-2"
              >
                <input type="hidden" name="id" value={a.id} />
                <Field name="date" id={`end-${a.id}`} type="date" label={t("hr.fields.endsOn")} />
              </SubmitForm>
            )}
          </li>
        ))}
      </ul>
      {manage && (
        <div className="mt-3">
          <SubmitForm
            tone="secondary"
            action={startActing}
            label={t("hr.startActing")}
            className="mt-2 grid gap-3 sm:grid-cols-3"
          >
            <input type="hidden" name="employee_id" value={e.id} />
            <Select
              name="position"
              id="acting-position"
              label={t("hr.fields.position")}
              required
              options={positions}
              className="sm:col-span-3"
            />
            <Field name="starts_on" id="acting-start" type="date" label={t("hr.fields.startsOn")} required />
            <Field name="ends_on" id="acting-end" type="date" label={t("hr.fields.endsOn")} />
            <Field name="note" id="acting-note" label={t("hr.fields.note")} className="sm:col-span-3" />
          </SubmitForm>
        </div>
      )}
    </section>
  );
}
