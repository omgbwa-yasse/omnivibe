import type { Metadata } from "next";
import Link from "next/link";

import { Field, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDateTime } from "@/lib/labels";
import { RISK_TONE, STATUS_TONE, breaches, privacyRefs, type BreachRow, type PrivacyRefs } from "@/lib/privacy";

import { PrivacyForm } from "../forms";
import { PrivacyTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("privacy.tabs.breaches") };
}

type Search = { state?: "all" };

/** F09–F10 — personal data breaches: anyone reports, the DPO assesses and notifies within the deadline. */
export default async function BreachesPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let refs: PrivacyRefs;
  let rows: BreachRow[];
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await privacyRefs(entity.id);
    rows = (await breaches(entity.id, sp.state ?? "open")).data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("privacy.title"), href: "/privacy" }, { label: t("privacy.tabs.breaches") }]} />
      <PrivacyTabs current="breaches" handle={r.handle || r.manage} manage={r.manage || r.report} />
      <div className="px-4 pt-4">
        {r.declare && (
          <div className="flex flex-wrap items-center gap-3">
            <p className="text-sm text-muted order-last w-full">{t("privacy.newBreachHint")}</p>
            <PrivacyForm path="breaches" label={t("privacy.newBreach")} redirectTo="breaches" primary>
              <input type="hidden" name="entity_id" value={entityId} />
              <Field id="nb-title" name="title" required label={t("privacy.form.title")} />
              <TextArea id="nb-desc" name="description" required rows={4} label={t("privacy.form.whatHappened")} />
              <Field id="nb-at" name="discovered_at" type="datetime-local" label={t("privacy.form.discoveredAt")} />
            </PrivacyForm>
          </div>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <section className="flex flex-col gap-3">
          <nav
            aria-label={t("privacy.stateFilter")}
            className="flex w-fit gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {([undefined, "all"] as const).map((s) => (
              <Link
                key={s ?? "open"}
                href={s ? `/privacy/breaches?state=${s}` : "/privacy/breaches"}
                className={chip(sp.state === s)}
              >
                {t(`privacy.state.${s ?? "open"}`)}
              </Link>
            ))}
          </nav>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("privacy.noBreach")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((b) => (
                <li key={b.id} className="flex flex-wrap items-start gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <Link href={`/privacy/breaches/${b.id}`} className="font-medium text-brand hover:underline">
                      {b.number} · {b.title}
                    </Link>
                    <p className="text-sm text-muted">
                      {t("privacy.discoveredAt", { date: formatDateTime(b.discovered_at, intl) })}
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    {b.status !== "closed" && !b.authority_notified_at && b.risk !== "none" && (
                      <Badge tone={b.deadline_passed ? "danger" : "warning"}>
                        {b.deadline_passed
                          ? t("privacy.deadlinePassed")
                          : t("privacy.hoursLeft", { n: Math.max(0, Math.floor(b.hours_left)) })}
                      </Badge>
                    )}
                    <Badge tone={RISK_TONE[b.risk]}>{t(`privacy.risk.${b.risk}`)}</Badge>
                    <Badge tone={STATUS_TONE[b.status]}>{t(`privacy.breachStatus.${b.status}`)}</Badge>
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
