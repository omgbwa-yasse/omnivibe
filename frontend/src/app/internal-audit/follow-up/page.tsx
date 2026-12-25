import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { SEVERITY_TONE, auditRefs, followUp, type AuditRefs, type FollowUpRow } from "@/lib/internal-audit";
import { formatDate } from "@/lib/labels";

import { AuditForm } from "../forms";
import { AuditTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("internalAudit.tabs.followUp") };
}

type Search = { scope?: "all"; state?: "done" | "all" };

/** F11 — action plans: mine by default; auditors and managers see those of their audits. */
export default async function FollowUpPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: FollowUpRow[];
  let refs: AuditRefs;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    refs = await auditRefs(entity.id);
    rows = await followUp({ entity: entity.id, scope: sp.scope === "all" ? "all" : "mine", state: sp.state ?? "open" });
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/internal-audit/follow-up?${p}`;
  };
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  const r = refs.rights;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("internalAudit.title"), href: "/internal-audit" },
          { label: t("internalAudit.tabs.followUp") },
        ]}
      />
      <AuditTabs current="followUp" plan={r.manage || r.report || r.audit} manage={r.manage} />
      <div className="flex flex-col gap-3 p-4">
        <div className="flex flex-wrap gap-2">
          <nav
            aria-label={t("internalAudit.scope.label")}
            className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {([undefined, "all"] as const).map((s) => (
              <Link key={s ?? "mine"} href={href({ scope: s })} className={chip(sp.scope === s)}>
                {t(`internalAudit.scope.${s ?? "mine"}`)}
              </Link>
            ))}
          </nav>
          <nav
            aria-label={t("internalAudit.state")}
            className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {([undefined, "done", "all"] as const).map((s) => (
              <Link key={s ?? "open"} href={href({ state: s })} className={chip(sp.state === s)}>
                {t(`internalAudit.actionFilter.${s ?? "open"}`)}
              </Link>
            ))}
          </nav>
        </div>
        {rows.length === 0 ? (
          <div className="card">
            <EmptyState title={t("internalAudit.noAction")} />
          </div>
        ) : (
          <ul className="card divide-y divide-line">
            {rows.map((x) => (
              <li key={x.id} className="flex flex-col gap-2 px-4 py-3">
                <div className="flex flex-wrap items-start gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="font-medium">{x.description}</p>
                    <Link href={`/internal-audit/${x.audit_id}`} className="text-sm text-brand hover:underline">
                      {x.number} · {x.finding_ref} {x.finding_title}
                    </Link>
                    <p className="text-sm text-muted">{x.owner}</p>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    <Badge tone={SEVERITY_TONE[x.severity]}>{t(`internalAudit.severity.${x.severity}`)}</Badge>
                    <Badge tone={x.overdue ? "danger" : x.status === "verified" ? "success" : "warning"}>
                      {formatDate(x.due_on, intl)}
                    </Badge>
                    <Badge tone="neutral">{t(`internalAudit.actionStatus.${x.status}`)}</Badge>
                  </div>
                </div>
                {x.evidence && (
                  <p className="text-sm text-muted">{t("internalAudit.evidence", { text: x.evidence })}</p>
                )}
                {x.review_note && (
                  <p className="text-sm text-muted">{t("internalAudit.reviewNote", { text: x.review_note })}</p>
                )}
                {x.can_implement && (
                  <AuditForm path={`actions/${x.id}/implement`} label={t("internalAudit.implement")} inline>
                    <input
                      name="evidence"
                      aria-label={t("internalAudit.form.evidence")}
                      placeholder={t("internalAudit.form.evidence")}
                      className="input h-9 min-w-64 flex-1"
                    />
                  </AuditForm>
                )}
                {x.can_verify && (
                  <div className="flex flex-wrap gap-2">
                    <AuditForm path={`actions/${x.id}/verify`} label={t("internalAudit.verify")} inline>
                      <input type="hidden" name="accepted" value="true" />
                    </AuditForm>
                    <AuditForm path={`actions/${x.id}/verify`} label={t("internalAudit.reject")} inline>
                      <input type="hidden" name="accepted" value="false" />
                      <input
                        name="note"
                        aria-label={t("internalAudit.form.reason")}
                        placeholder={t("internalAudit.form.reason")}
                        className="input h-9 w-48"
                      />
                    </AuditForm>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
