import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { PRIORITY_TONE, STATUS_TONE, customers, fieldRefs, planning, type FieldRefs, type Planning } from "@/lib/field";
import { formatDate } from "@/lib/labels";

import { RequestForm } from "./forms";
import { FieldTabs } from "./tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("field.title") };
}

const iso = (d: Date) => d.toISOString().slice(0, 10);
const shift = (day: string, n: number) => {
  const d = new Date(`${day}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return iso(d);
};

/** F11 — day planning per technician, the queue of unscheduled requests, F04 request form. */
export default async function FieldPage({ searchParams }: { searchParams: Promise<{ day?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let entityId = 0;
  let refs: FieldRefs | null = null;
  let plan: Planning | null = null;
  let custs: { value: string; label: string }[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await fieldRefs(entity.id);
    const [p, c] = await Promise.all([
      refs.rights.view || refs.rights.dispatch ? planning(entity.id, sp.day) : null,
      refs.rights.request ? customers(entity.id) : [],
    ]);
    plan = p;
    custs = c.map((x) => ({ value: x.id, label: x.name }));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const types = refs.types.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.label }));
  const time = (s: string | null) =>
    s ? new Intl.DateTimeFormat(intl, { hour: "2-digit", minute: "2-digit" }).format(new Date(s)) : "";
  const day = plan?.day ?? sp.day ?? iso(new Date());
  return (
    <>
      <ControlPanel crumbs={[{ label: t("field.title") }]} />
      <FieldTabs current="planning" />
      <div className="flex justify-end px-4 pt-4">
        {refs.rights.request && (
          <DialogSlot label={t("field.newRequest")}>
            <RequestForm entityId={entityId} customers={custs} types={types} />
          </DialogSlot>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-4">
          {plan ? (
            <>
              <div className="flex items-center gap-2">
                <Link href={`/field?day=${shift(day, -1)}`} className="btn-secondary" aria-label={t("field.prevDay")}>
                  ‹
                </Link>
                <h2 className="font-medium">{formatDate(day, intl)}</h2>
                <Link href={`/field?day=${shift(day, 1)}`} className="btn-secondary" aria-label={t("field.nextDay")}>
                  ›
                </Link>
              </div>
              {plan.technicians.length === 0 ? (
                <div className="card">
                  <EmptyState title={t("field.noTechnician")} />
                </div>
              ) : (
                <ul className="card divide-y divide-line">
                  {plan.technicians.map((tech) => (
                    <li key={tech.id} className="flex flex-col gap-2 px-4 py-3 sm:flex-row">
                      <div className="flex w-44 shrink-0 items-center gap-2">
                        <span aria-hidden className="size-3 rounded-full" style={{ background: tech.color }} />
                        <span className="font-medium">{tech.name}</span>
                      </div>
                      <div className="flex flex-1 flex-wrap gap-2">
                        {tech.slots.length === 0 && <span className="text-sm text-muted">{t("field.free")}</span>}
                        {tech.slots.map((s) => (
                          <Link
                            key={s.id}
                            href={`/field/${s.id}`}
                            className="rounded-md border border-line px-2 py-1 text-sm hover:border-brand"
                            style={{ borderLeft: `4px solid ${tech.color}` }}
                          >
                            <span className="tabular-nums">
                              {time(s.start)}–{time(s.end)}
                            </span>{" "}
                            · {s.customer_name}{" "}
                            <Badge tone={STATUS_TONE[s.status]}>{t(`field.status.${s.status}`)}</Badge>
                          </Link>
                        ))}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
              <section className="card">
                <h2 className="border-b border-line px-4 py-3 font-medium">
                  {t("field.queue")} ({plan.queue.length})
                </h2>
                {plan.queue.length === 0 ? (
                  <EmptyState title={t("field.queueEmpty")} />
                ) : (
                  <ul className="divide-y divide-line">
                    {plan.queue.map((s) => (
                      <li key={s.id} className="flex items-start gap-3 px-4 py-3">
                        <div className="min-w-0 flex-1">
                          <Link href={`/field/${s.id}`} className="font-medium text-brand hover:underline">
                            <span className="font-mono">{s.number}</span> · {s.title}
                          </Link>
                          <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-muted">
                            <span>{s.customer_name}</span>
                            <span>{s.city || s.site_name}</span>
                            <span>{s.type_label}</span>
                            {s.wanted_by && <span>{t("field.wantedBy", { date: formatDate(s.wanted_by, intl) })}</span>}
                            {s.attempts > 0 && <span>{t("field.attempts", { count: s.attempts })}</span>}
                          </p>
                        </div>
                        <Badge tone={PRIORITY_TONE[s.priority]}>{t(`field.priority.${s.priority}`)}</Badge>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </>
          ) : (
            <div className="card">
              <EmptyState title={t("field.requesterOnly")} />
            </div>
          )}
        </div>
      </div>
    </>
  );
}
