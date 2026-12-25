import type { Metadata } from "next";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { swapsToApprove } from "@/lib/shifts";

import { swapAction } from "../actions";
import { ShiftsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("shifts.tabs.approvals") };
}

/** F11 — swaps accepted by the colleague, waiting for the manager (SoD1: never one's own). */
export default async function ApprovalsPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows;
  try {
    rows = await swapsToApprove(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("shifts.title"), href: "/shifts" }, { label: t("shifts.tabs.approvals") }]} />
      <ShiftsTabs current="/shifts/approvals" />
      <div className="p-4">
        {rows.length === 0 ? (
          <EmptyState title={t("shifts.nothingToApprove")} />
        ) : (
          <section className="card divide-y divide-line p-4">
            {rows.map((w) => (
              <div key={w.id} className="flex flex-wrap items-end gap-3 py-3 text-sm">
                <div className="min-w-64">
                  <div className="font-medium">
                    {w.requester_name} ⇄ {w.colleague_name}
                  </div>
                  <div className="text-muted">
                    {formatDate(w.date, intl)}
                    {w.their_date ? ` ⇄ ${formatDate(w.their_date, intl)}` : ` — ${t("shifts.giveAway")}`}
                  </div>
                  {w.note && <div className="text-muted italic">{w.note}</div>}
                </div>
                {w.allowed_actions.includes("decide") && (
                  <>
                    <SubmitForm action={swapAction} label={t("shifts.approve")}>
                      <input type="hidden" name="id" value={w.id} />
                      <input type="hidden" name="action" value="decide" />
                      <input type="hidden" name="yes" value="true" />
                    </SubmitForm>
                    <SubmitForm action={swapAction} label={t("shifts.reject")} tone="secondary">
                      <input type="hidden" name="id" value={w.id} />
                      <input type="hidden" name="action" value="decide" />
                      <input type="hidden" name="yes" value="false" />
                      <Field name="note" label={t("shifts.note")} className="w-48" />
                    </SubmitForm>
                  </>
                )}
              </div>
            ))}
          </section>
        )}
      </div>
    </>
  );
}
