import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate, formatDateTime } from "@/lib/labels";
import { agenda, type Agenda } from "@/lib/legal";

import { LegalTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("legal.tabs.agenda") };
}

/** F11 — hearings and deadlines ahead, overdue deadlines first. */
export default async function AgendaPage({ searchParams }: { searchParams: Promise<{ days?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const days = Number(sp.days) || 30;
  let a: Agenda;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    a = await agenda(entity.id, days);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("legal.title"), href: "/legal" }, { label: t("legal.tabs.agenda") }]} />
      <LegalTabs current="agenda" />
      <div className="flex flex-col gap-4 p-4">
        <nav aria-label={t("legal.period")} className="flex w-fit gap-1 rounded-lg border border-line bg-surface p-0.5">
          {[7, 30, 90].map((d) => (
            <Link key={d} href={`/legal/agenda?days=${d}`} className={chip(days === d)}>
              {t("legal.nextDays", { count: d })}
            </Link>
          ))}
        </nav>
        <div className="grid gap-4 lg:grid-cols-2">
          <section className="card">
            <h2 className="border-b border-line px-4 py-3 font-medium">{t("legal.deadlines")}</h2>
            {a.deadlines.length === 0 ? (
              <EmptyState title={t("legal.noDeadline")} />
            ) : (
              <ul className="divide-y divide-line">
                {a.deadlines.map((d) => (
                  <li key={d.id} className="flex items-start gap-3 px-4 py-3">
                    <div className="min-w-0 flex-1">
                      <p className="font-medium">{d.title}</p>
                      <Link href={`/legal/${d.matter_id}`} className="text-sm text-brand hover:underline">
                        {d.number} · {d.matter_title}
                      </Link>
                      {d.owner && <p className="text-sm text-muted">{d.owner}</p>}
                    </div>
                    <Badge tone={d.overdue ? "danger" : "warning"}>{formatDate(d.due_on, intl)}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </section>
          <section className="card">
            <h2 className="border-b border-line px-4 py-3 font-medium">{t("legal.hearings")}</h2>
            {a.hearings.length === 0 ? (
              <EmptyState title={t("legal.noHearing")} />
            ) : (
              <ul className="divide-y divide-line">
                {a.hearings.map((h) => (
                  <li key={h.id} className="px-4 py-3">
                    <p className="font-medium tabular-nums">{formatDateTime(h.starts_at, intl)}</p>
                    <Link href={`/legal/${h.matter_id}`} className="text-sm text-brand hover:underline">
                      {h.number} · {h.title}
                    </Link>
                    <p className="text-sm text-muted">
                      {t(`legal.hearingKind.${h.kind}`)}
                      {h.jurisdiction && ` · ${h.jurisdiction}`}
                      {h.room && ` · ${h.room}`}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </>
  );
}
