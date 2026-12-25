import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { equipmentList, requests, type RequestRow } from "@/lib/maintenance";

import { MaintenanceTabs } from "../tabs";
import { RequestForm, TriageButtons } from "./forms";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("maintenance.tabs.requests") };
}

const TONE = { new: "warning", converted: "success", rejected: "neutral" } as const;

/** F06 signal a failure, F07 triage (accept → work order, reject with a reason). */
export default async function RequestsPage({ searchParams }: { searchParams: Promise<{ status?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: RequestRow[] = [];
  let entityId = 0;
  let eqOptions: { value: string; label: string }[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    rows = (await requests({ entity: entity.id, status: sp.status ?? "new", limit: 100 })).data;
    eqOptions = (await equipmentList({ entity: entity.id, limit: 200 }).catch(() => ({ data: [] }))).data.map((e) => ({
      value: e.id,
      label: `${e.code} ${e.name}`,
    }));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const chip = (s: string) =>
    `rounded-md px-3 py-1 text-sm font-medium ${(sp.status ?? "new") === s ? "bg-brand-subtle text-brand" : "text-muted"}`;
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("maintenance.title"), href: "/maintenance" }, { label: t("maintenance.tabs.requests") }]}
      />
      <MaintenanceTabs current="requests" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("maintenance.request.new")}>
          <RequestForm entityId={entityId} equipment={eqOptions} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-3">
          <nav
            aria-label={t("maintenance.state")}
            className="flex w-fit gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {(["new", "converted", "rejected"] as const).map((s) => (
              <Link key={s} href={`/maintenance/requests?status=${s}`} className={chip(s)}>
                {t(`maintenance.request.status.${s}`)}
              </Link>
            ))}
          </nav>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("maintenance.request.empty")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((r) => (
                <li key={r.id} className="flex flex-col gap-2 px-4 py-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-medium">
                        <span className="font-mono">{r.number}</span> · {r.equipment_label ?? "—"}
                      </p>
                      <p className="text-sm">{r.description}</p>
                      <p className="text-sm text-muted">
                        {r.requester_name} · {formatDate(r.created_at, intl)} · {t(`maintenance.urgency.${r.urgency}`)}
                      </p>
                      {r.reject_reason && <p className="text-sm text-muted">{r.reject_reason}</p>}
                      {r.work_order_id && (
                        <Link
                          href={`/maintenance/work-orders/${r.work_order_id}`}
                          className="text-sm text-brand hover:underline"
                        >
                          {r.work_order_number}
                        </Link>
                      )}
                    </div>
                    <Badge tone={TONE[r.status]}>{t(`maintenance.request.status.${r.status}`)}</Badge>
                  </div>
                  {r.allowed_actions.length > 0 && <TriageButtons id={r.id} />}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}
