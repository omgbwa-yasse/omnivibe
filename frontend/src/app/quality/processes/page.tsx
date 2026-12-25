import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { processes, type ProcessRow } from "@/lib/quality";

import { MeasurementForm, ObjectiveForm, ProcessForm } from "../forms";
import { QualityTabs } from "../tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("quality.tabs.processes") };
}

const KINDS = ["management", "realisation", "support"] as const;

/** F01, F02 — process map, owners, objectives and their last measurement (RG11). */
export default async function ProcessesPage() {
  const { t, intl } = await getT();
  let rows: ProcessRow[] = [];
  let entityId = 0;
  let members: Member[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    rows = (await processes(entity.id)).data;
    members = await entityMembers(entity.id).catch(() => []);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("quality.title"), href: "/quality" }, { label: t("quality.tabs.processes") }]}
      />
      <QualityTabs current="processes" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("quality.newProcess")}>
          <ProcessForm entityId={entityId} members={members.map((m) => ({ value: m.id, label: m.name }))} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-4">
          {rows.length === 0 && (
            <div className="card">
              <EmptyState title={t("quality.noProcess")} />
            </div>
          )}
          {KINDS.map((k) => {
            const group = rows.filter((p) => p.kind === k);
            if (group.length === 0) return null;
            return (
              <section key={k} aria-labelledby={`kind-${k}`} className="flex flex-col gap-2">
                <h2 id={`kind-${k}`} className="text-sm font-semibold text-muted uppercase">
                  {t(`quality.processKind.${k}`)}
                </h2>
                {group.map((p) => (
                  <article key={p.id} className="card flex flex-col gap-3 p-4">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <h3 className="font-medium">
                          <span className="font-mono">{p.code}</span> · {p.name}
                        </h3>
                        <p className="text-sm text-muted">
                          {t("quality.form.pilot")} : {p.owner_name ?? t("quality.noPilot")}
                          {p.unit_name && ` · ${p.unit_name}`}
                        </p>
                      </div>
                      {p.open_ncs > 0 && <Badge tone="warning">{t("quality.openNcs", { count: p.open_ncs })}</Badge>}
                    </div>
                    {p.purpose && <p className="text-sm">{p.purpose}</p>}
                    {p.objectives.length > 0 && (
                      <ul className="flex flex-col gap-3">
                        {p.objectives.map((o) => (
                          <li key={o.id} className="rounded-md border border-line p-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <p className="text-sm font-medium">
                                {o.title} ({o.direction === "up" ? "≥" : "≤"} {Number(o.target)} {o.unit_label})
                              </p>
                              {o.achieved === null ? (
                                <Badge>{t("quality.notMeasured")}</Badge>
                              ) : (
                                <Badge tone={o.achieved ? "success" : "danger"}>
                                  {Number(o.last_value)} {o.unit_label} · {formatDate(o.last_period, intl)}
                                </Badge>
                              )}
                            </div>
                            <MeasurementForm objectiveId={o.id} />
                          </li>
                        ))}
                      </ul>
                    )}
                    <ObjectiveForm processId={p.id} />
                  </article>
                ))}
              </section>
            );
          })}
        </div>
      </div>
    </>
  );
}
