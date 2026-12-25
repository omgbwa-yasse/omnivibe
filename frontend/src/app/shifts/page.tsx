import type { Metadata } from "next";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { colleagues, hm, me, SWAP_TONE } from "@/lib/shifts";

import { requestSwap, swapAction } from "./actions";
import { ShiftsTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("shifts.title") };
}

/** F12 — « Mon planning »: my published shifts (6 weeks), iCalendar link, my swaps (F11). */
export default async function MyShiftsPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data, mates;
  try {
    data = await me(entity.id);
    mates = data.employee ? await colleagues(entity.id).catch(() => []) : [];
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const ics = `/shifts/file?path=${encodeURIComponent("shifts/me/ics")}&entity=${entity.id}`;
  const head = (
    <>
      <ControlPanel
        crumbs={[{ label: t("shifts.title") }]}
        actions={
          data.employee ? (
            <a className="btn-secondary h-8" href={ics}>
              iCalendar
            </a>
          ) : undefined
        }
      />
      <ShiftsTabs current="/shifts" />
    </>
  );
  if (!data.employee)
    return (
      <>
        {head}
        <div className="p-4">
          <EmptyState title={t("shifts.noFile")} />
        </div>
      </>
    );
  const targets = mates.flatMap((c) => [
    { value: `${c.id}|`, label: `${c.name} — ${t("shifts.giveAway")}` },
    ...c.shifts.map((x) => ({ value: `${c.id}|${x.id}`, label: `${c.name} — ${formatDate(x.date, intl)} ${x.label}` })),
  ]);
  return (
    <>
      {head}
      <div className="grid gap-4 p-4 lg:grid-cols-3">
        <section aria-labelledby="mine" className="card p-4 lg:col-span-2">
          <h2 id="mine" className="mb-2 text-lg font-semibold">
            {t("shifts.myShifts")}
          </h2>
          {!data.shifts?.length && <p className="text-sm text-muted">{t("shifts.noShift")}</p>}
          <ul className="divide-y divide-line">
            {(data.shifts ?? []).map((x) => (
              <li key={x.id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
                <span className="w-36 font-medium">{formatDate(x.date, intl)}</span>
                <span
                  className="rounded px-2 py-0.5 text-xs font-semibold text-white"
                  style={{ backgroundColor: x.color }}
                >
                  {x.shift_type_code || t("shifts.free")}
                </span>
                <span className="tabular-nums">
                  {x.start} – {x.end}
                </span>
                <span className="text-muted">{x.post_name}</span>
                {x.kind === "on_call" && <Badge tone="warning">{t("shifts.kind.on_call")}</Badge>}
                <span className="text-muted tabular-nums">{hm(x.minutes)}</span>
                {targets.length > 0 && (
                  <div className="ml-auto">
                    <SubmitForm action={requestSwap} label={t("shifts.askSwap")} tone="secondary">
                      <input type="hidden" name="entity_id" value={entity.id} />
                      <input type="hidden" name="shift_id" value={x.id} />
                      <select name="target" required className="input h-8" aria-label={t("shifts.colleague")}>
                        {targets.map((o) => (
                          <option key={o.value} value={o.value}>
                            {o.label}
                          </option>
                        ))}
                      </select>
                      <Field name="note" label={t("shifts.note")} className="w-48" />
                    </SubmitForm>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="swaps" className="card p-4">
          <h2 id="swaps" className="mb-2 text-lg font-semibold">
            {t("shifts.mySwaps")}
          </h2>
          {!data.swaps?.length && <p className="text-sm text-muted">—</p>}
          <ul className="divide-y divide-line">
            {(data.swaps ?? []).map((w) => (
              <li key={w.id} className="space-y-1 py-2 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <span>
                    {w.requester_name} → {w.colleague_name}
                  </span>
                  <Badge tone={SWAP_TONE[w.status]}>{t(`shifts.swapStatus.${w.status}`)}</Badge>
                </div>
                <div className="text-muted">
                  {formatDate(w.date, intl)}
                  {w.their_date ? ` ⇄ ${formatDate(w.their_date, intl)}` : ""}
                </div>
                <div className="flex flex-wrap gap-2">
                  {w.allowed_actions.includes("answer") && (
                    <>
                      <SubmitForm action={swapAction} label={t("shifts.accept")}>
                        <input type="hidden" name="id" value={w.id} />
                        <input type="hidden" name="action" value="answer" />
                        <input type="hidden" name="yes" value="true" />
                      </SubmitForm>
                      <SubmitForm action={swapAction} label={t("shifts.refuse")} tone="secondary">
                        <input type="hidden" name="id" value={w.id} />
                        <input type="hidden" name="action" value="answer" />
                        <input type="hidden" name="yes" value="false" />
                      </SubmitForm>
                    </>
                  )}
                  {w.allowed_actions.includes("cancel") && (
                    <SubmitForm action={swapAction} label={t("shifts.cancel")} tone="secondary">
                      <input type="hidden" name="id" value={w.id} />
                      <input type="hidden" name="action" value="cancel" />
                    </SubmitForm>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
