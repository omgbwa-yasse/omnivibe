import type { Metadata } from "next";
import Link from "next/link";

import { ActionButtons } from "@/components/action-buttons";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listExits, listMovements } from "@/lib/hr";
import { formatDate } from "@/lib/labels";

import { hrTransition } from "../actions";
import { HrTabs } from "../hr-tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("hr.tabs.approvals") };
}

/** F11 / F14 — movements and exits waiting for a decision (SoD enforced by the API). */
export default async function ApprovalsPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let loaded;
  try {
    loaded = await Promise.all([listMovements(entity.id, "submitted"), listExits(entity.id, "draft,notified")]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const [movements, exits] = loaded;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("hr.title"), href: "/hr" }, { label: t("hr.tabs.approvals") }]} />
      <HrTabs current="/hr/approvals" />
      <div className="flex flex-col gap-4 p-4">
        <Link href="/hr/self-service" className="btn-secondary self-start">
          Demandes des salariés (espace salarié)
        </Link>
        <section aria-labelledby="mv" className="card p-4">
          <h2 id="mv" className="mb-2 text-lg font-semibold">
            {t("hr.movementsToApprove")}
          </h2>
          {movements.length === 0 && <p className="text-sm text-muted">{t("hr.nothing")}</p>}
          <ul className="divide-y divide-line">
            {movements.map((m) => (
              <li key={m.id} className="flex flex-wrap items-end gap-3 py-2 text-sm">
                <Link href={`/hr/${m.employee_id}`} className="font-medium text-brand hover:underline">
                  {m.employee_name}
                </Link>
                <span>{t(`hr.movementKind.${m.kind}`)}</span>
                <span className="text-muted">{formatDate(m.effective_on, intl)}</span>
                <span className="text-muted">{m.created_by_name}</span>
                <ActionButtons
                  action={hrTransition}
                  hidden={{ kind: "movements", id: m.id }}
                  choices={["approve", "reject", "cancel"].map((a) => ({ value: a, label: t(`hr.actions.${a}`) }))}
                  reasonLabel={t("hr.fields.reason")}
                  reasonId={`r-${m.id}`}
                />
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="ex" className="card p-4">
          <h2 id="ex" className="mb-2 text-lg font-semibold">
            {t("hr.exitsInProgress")}
          </h2>
          {exits.length === 0 && <p className="text-sm text-muted">{t("hr.nothing")}</p>}
          <ul className="divide-y divide-line">
            {exits.map((x) => (
              <li key={x.id} className="flex flex-wrap items-end gap-3 py-2 text-sm">
                <Link href={`/hr/${x.employee_id}`} className="font-medium text-brand hover:underline">
                  {x.employee_name}
                </Link>
                <span>{x.reason_name}</span>
                <span className="text-muted">{x.effective_on ? formatDate(x.effective_on, intl) : "—"}</span>
                <span>{t(`hr.exitStatus.${x.status}`)}</span>
                <ActionButtons
                  action={hrTransition}
                  hidden={{ kind: "exits", id: x.id }}
                  choices={[...(x.status === "draft" ? ["notify"] : ["approve"]), "cancel"].map((a) => ({
                    value: a,
                    label: t(`hr.actions.${a}`),
                  }))}
                  reasonLabel={t("hr.fields.reason")}
                  reasonId={`x-${x.id}`}
                />
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
