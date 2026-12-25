import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { ActionButtons } from "@/components/action-buttons";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Unit, allRows, entityMembers, type UnitRow } from "@/lib/api";
import { adjustments, anomalies, LEAVE_TONE, leaveRequests, me, minutes, overtime } from "@/lib/attendance";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

import {
  approveAdjustment,
  collectiveAbsence,
  decideOvertime,
  delegateApprovals,
  requestAction,
  settleAnomaly,
} from "../actions";
import { AttendanceTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("attendance.tabs.approvals") };
}

/** F10/F11, F05, F06, F08 — everything waiting for a decision (SoD enforced by the API). */
export default async function ApprovalsPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let loaded;
  try {
    loaded = await Promise.all([
      leaveRequests({ entity: entity.id, scope: "to_approve", limit: 100 }),
      anomalies(entity.id).catch(() => ({ data: [], total: 0 })),
      overtime(entity.id).catch(() => ({ data: [], total: 0 })),
      adjustments(entity.id).catch(() => []),
      entityMembers(entity.id).catch(() => []),
      allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")).catch(() => []),
      me(entity.id).catch(() => null),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const [reqs, anos, ots, adjs, members, units, mine] = loaded;
  const empty = <p className="text-sm text-muted">{t("attendance.nothing")}</p>;
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("attendance.title"), href: "/attendance" }, { label: t("attendance.tabs.approvals") }]}
      />
      <AttendanceTabs current="/attendance/approvals" />
      <div className="flex flex-col gap-4 p-4">
        <section aria-labelledby="rq" className="card p-4">
          <h2 id="rq" className="mb-2 text-lg font-semibold">
            {t("attendance.requestsToApprove")}
          </h2>
          {reqs.data.length === 0 && empty}
          <ul className="divide-y divide-line">
            {reqs.data.map((r) => (
              <li key={r.id} className="flex flex-wrap items-end gap-3 py-2 text-sm">
                <span className="font-medium">{r.employee_name}</span>
                <span>{r.absence_type_name || t("attendance.absent")}</span>
                <span className="text-muted">
                  {formatDate(r.starts_on, intl)} → {formatDate(r.ends_on, intl)} ({r.days})
                </span>
                <Badge tone={LEAVE_TONE[r.status]}>{t(`attendance.status.${r.status}`)}</Badge>
                <ActionButtons
                  action={requestAction}
                  hidden={{ id: String(r.id) }}
                  choices={r.allowed_actions
                    .filter((a) => ["approve", "reject", "cancel"].includes(a))
                    .map((a) => ({ value: a, label: t(`attendance.actions.${a}`) }))}
                  reasonLabel={t("attendance.note")}
                  reasonName="note"
                  reasonId={`n-${r.id}`}
                />
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="an" className="card p-4">
          <h2 id="an" className="mb-2 text-lg font-semibold">
            {t("attendance.anomalies")}
          </h2>
          {anos.data.length === 0 && empty}
          <ul className="divide-y divide-line">
            {anos.data.map((a) => (
              <li key={a.id} className="flex flex-wrap items-end gap-3 py-2 text-sm">
                <span className="font-medium">{a.employee_name}</span>
                <span>{formatDate(a.date, intl)}</span>
                <span>{t(`attendance.anomalyKind.${a.kind}`)}</span>
                {a.minutes > 0 && <span className="text-muted">{minutes(a.minutes)}</span>}
                <ActionButtons
                  action={settleAnomaly}
                  hidden={{ id: String(a.id) }}
                  choices={[
                    { value: "accept", label: t("attendance.settle.accept") },
                    { value: "dismiss", label: t("attendance.settle.dismiss") },
                  ]}
                  reasonLabel={t("attendance.reason")}
                  reasonRequired
                  reasonId={`a-${a.id}`}
                />
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="ot" className="card p-4">
          <h2 id="ot" className="mb-2 text-lg font-semibold">
            {t("attendance.overtimeToDecide")}
          </h2>
          {ots.data.length === 0 && empty}
          <ul className="divide-y divide-line">
            {ots.data.map((o) => (
              <li key={o.id} className="flex flex-wrap items-end gap-3 py-2 text-sm">
                <span className="font-medium">{o.employee_name}</span>
                <span>{formatDate(o.date, intl)}</span>
                <span>{o.rule_name}</span>
                <span className="tabular-nums">{minutes(o.minutes)}</span>
                <ActionButtons
                  action={decideOvertime}
                  name="decision"
                  hidden={{ id: String(o.id) }}
                  choices={["approve", "bank", "reject"].map((a) => ({
                    value: a,
                    label: t(`attendance.actions.${a}`),
                  }))}
                  reasonLabel={t("attendance.note")}
                  reasonName="note"
                  reasonId={`o-${o.id}`}
                />
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="adj" className="card p-4">
          <h2 id="adj" className="mb-2 text-lg font-semibold">
            {t("attendance.adjustments")}
          </h2>
          {adjs.length === 0 && empty}
          <ul className="divide-y divide-line">
            {adjs.map((m) => (
              <li key={m.id} className="flex flex-wrap items-end gap-3 py-2 text-sm">
                <span className="font-medium">{m.employee_name}</span>
                <span>
                  {m.absence_type_code} : {m.days}
                </span>
                <span className="text-muted">{m.reason}</span>
                <SubmitForm action={approveAdjustment} label={t("attendance.actions.approve")} tone="secondary">
                  <input type="hidden" name="id" value={m.id} />
                </SubmitForm>
              </li>
            ))}
          </ul>
        </section>
        <section aria-labelledby="dl" className="card p-4">
          <h2 id="dl" className="mb-2 text-lg font-semibold">
            {t("attendance.delegation")}
          </h2>
          <p className="mb-2 text-sm text-muted">{t("attendance.delegationHelp")}</p>
          <SubmitForm action={delegateApprovals} label={t("attendance.delegate")} tone="secondary">
            <input type="hidden" name="entity_id" value={entity.id} />
            <Select
              picker
              name="delegate_id"
              label={t("attendance.delegateTo")}
              required
              options={members.map((u) => ({ value: u.id, label: u.name }))}
            />
            <Field name="starts_on" type="date" label={t("attendance.from")} required />
            <Field name="ends_on" type="date" label={t("attendance.to")} required />
          </SubmitForm>
        </section>

        <section aria-labelledby="co" className="card p-4">
          <h2 id="co" className="mb-2 text-lg font-semibold">
            {t("attendance.collective")}
          </h2>
          <SubmitForm action={collectiveAbsence} label={t("attendance.create")} tone="secondary">
            <input type="hidden" name="entity_id" value={entity.id} />
            <Select
              name="absence_type_id"
              label={t("attendance.type")}
              required
              options={(mine?.absence_types ?? []).map((a) => ({ value: a.id, label: a.name }))}
            />
            <Select
              name="unit_id"
              label={t("attendance.unit")}
              placeholder={t("attendance.wholeEntity")}
              options={units.map((u) => ({ value: u.id, label: u.name }))}
            />
            <Field name="starts_on" type="date" label={t("attendance.from")} required />
            <Field name="ends_on" type="date" label={t("attendance.to")} />
            <Field name="reason" label={t("attendance.reason")} required className="w-56" />
          </SubmitForm>
        </section>
      </div>
    </>
  );
}
