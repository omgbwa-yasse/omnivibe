import type { Metadata } from "next";
import Link from "next/link";
import { CheckCircle2, Circle } from "lucide-react";

import { ApiErrorState, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { formatDate, formatDateTime } from "@/lib/labels";
import { references, workOrder, type References, type WorkOrderDetail } from "@/lib/maintenance";

import { WorkOrderPanel } from "./panel";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const wo = await workOrder(id).catch(() => null);
  return { title: wo ? `${wo.number} · ${wo.title}` : (await getT()).t("maintenance.title") };
}

/** Work order sheet: planning, execution (operations, labour, parts), closing, costs (RG10). */
export default async function WorkOrderPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let wo: WorkOrderDetail;
  let refs: References;
  let members: Member[];
  try {
    wo = await workOrder(id);
    [refs, members] = await Promise.all([references(wo.entity_id), entityMembers(wo.entity_id).catch(() => [])]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const opt = (rows: { id: number; label: string }[]) => rows.map((r) => ({ value: r.id, label: r.label }));
  return (
    <>
      <ControlPanel crumbs={[{ label: t("maintenance.title"), href: "/maintenance" }, { label: wo.number }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(wo.status)}
          steps={flowSteps("workOrder", String(wo.status), (v) => t(`maintenance.status.${v}`))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_20rem]">
        <div className="flex flex-col gap-4">
          <section className="card p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <h1 className="text-lg font-semibold">
                <span className="font-mono">{wo.number}</span> · {wo.title}
              </h1>
              <span className="flex items-center gap-2">
                <a
                  href={`/maintenance/work-orders/${wo.id}/pdf`}
                  target="_blank"
                  rel="noopener"
                  className="btn-secondary h-8"
                >
                  {t("maintenance.print")}
                </a>
              </span>
            </div>
            <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-sm md:grid-cols-3">
              <Item label={t("maintenance.form.kind")}>{t(`maintenance.kind.${wo.kind}`)}</Item>
              <Item label={t("maintenance.form.priority")}>{t(`maintenance.priority.${wo.priority}`)}</Item>
              <Item label={t("maintenance.form.equipment")}>
                {wo.equipment_id ? (
                  <Link href={`/maintenance/equipment/${wo.equipment_id}`} className="text-brand hover:underline">
                    {wo.equipment_label}
                  </Link>
                ) : (
                  "—"
                )}
              </Item>
              <Item label={t("maintenance.form.technician")}>{wo.technician_name ?? "—"}</Item>
              <Item label={t("maintenance.form.plannedStart")}>{formatDateTime(wo.planned_start, intl)}</Item>
              <Item label={t("maintenance.form.dueOn")}>{formatDate(wo.due_on, intl)}</Item>
              {wo.downtime_minutes !== null && (
                <Item label={t("maintenance.form.downtime")}>{wo.downtime_minutes} min</Item>
              )}
              {wo.hold_reason && <Item label={t("maintenance.form.holdReason")}>{wo.hold_reason}</Item>}
              {wo.cancel_reason && <Item label={t("maintenance.form.cancelReason")}>{wo.cancel_reason}</Item>}
            </dl>
            {wo.description && <p className="mt-3 whitespace-pre-line text-sm">{wo.description}</p>}
            {wo.report && (
              <div className="mt-3 rounded-md bg-gray-100 p-3 text-sm dark:bg-gray-900">
                <p className="font-medium">{t("maintenance.form.report")}</p>
                <p className="whitespace-pre-line">{wo.report}</p>
              </div>
            )}
          </section>

          <section className="card p-4" aria-labelledby="ops">
            <h2 id="ops" className="mb-2 font-medium">
              {t("maintenance.operations")}
            </h2>
            {wo.operations.length === 0 ? (
              <p className="text-sm text-muted">{t("maintenance.noOperations")}</p>
            ) : (
              <ul className="flex flex-col gap-1">
                {wo.operations.map((op) => (
                  <li key={op.id} className="flex items-center gap-2 text-sm">
                    {op.done ? (
                      <CheckCircle2 className="size-4 text-success-text" aria-hidden />
                    ) : (
                      <Circle className="size-4 text-muted" aria-hidden />
                    )}
                    <span className="sr-only">{op.done ? t("maintenance.opDone") : t("maintenance.opTodo")}</span>
                    <span className="flex-1">
                      {op.label}
                      {op.mandatory && " *"}
                    </span>
                    {op.measure && <span className="font-mono text-muted">{op.measure}</span>}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="card p-4" aria-labelledby="costs">
            <h2 id="costs" className="mb-2 font-medium">
              {t("maintenance.costs.title")}
            </h2>
            <dl className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
              {(["labor", "parts", "external", "total"] as const).map((k) => (
                <Item key={k} label={t(`maintenance.costs.${k}`)}>
                  <span className="tabular-nums">{Number(wo.costs[k]).toLocaleString(intl)}</span>
                </Item>
              ))}
            </dl>
            {wo.labor.length > 0 && (
              <ul className="mt-3 text-sm text-muted">
                {wo.labor.map((l) => (
                  <li key={l.id}>
                    {formatDate(l.work_date, intl)} · {l.technician_name} · {l.minutes} min
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>

        <aside className="card h-fit p-4">
          <WorkOrderPanel
            wo={wo}
            members={members}
            modes={opt(refs["failure-modes"])}
            causes={opt(refs["failure-causes"])}
            remedies={opt(refs.remedies)}
          />
        </aside>
      </div>
    </>
  );
}

function Item({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}
