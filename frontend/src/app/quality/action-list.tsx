import type { TFunction } from "i18next";

import { Badge } from "@/components/ui";
import { formatDate } from "@/lib/labels";
import { ACTION_TONE, type ActionRow } from "@/lib/quality";

import { ActionSteps } from "./forms";

/** Actions with what the reader may do on each (shared by the NC sheet and the actions page). */
export function ActionList({
  rows,
  t,
  intl,
  showNc = false,
}: {
  rows: ActionRow[];
  t: TFunction;
  intl: string;
  showNc?: boolean;
}) {
  return (
    <ul className="divide-y divide-line">
      {rows.map((a) => (
        <li key={a.id} id={a.id} className="flex flex-col gap-2 py-3">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <p className="font-medium">
                <span className="font-mono">{a.number}</span> · {a.title}
              </p>
              <p className="text-sm text-muted">
                {t(`quality.kind.${a.kind}`)}
                {showNc && a.nonconformity_number && ` · ${a.nonconformity_number}`} · {a.owner_name} ·{" "}
                <span className={a.overdue ? "font-medium text-danger-text" : ""}>
                  {t("quality.dueOn", { date: formatDate(a.due_on, intl) })}
                </span>
              </p>
            </div>
            <div className="flex gap-2">
              {a.overdue && <Badge tone="danger">{t("quality.overdue")}</Badge>}
              {a.status === "verified" ? (
                <Badge tone={a.effective ? "success" : "danger"}>
                  {t(a.effective ? "quality.effective" : "quality.ineffective")}
                </Badge>
              ) : (
                <Badge tone={ACTION_TONE[a.status]}>{t(`quality.actionStatus.${a.status}`)}</Badge>
              )}
            </div>
          </div>
          {a.result && <p className="text-sm whitespace-pre-line">{a.result}</p>}
          {a.verification_comment && (
            <p className="text-sm text-muted">
              {a.verified_by_name} : {a.verification_comment}
            </p>
          )}
          <ActionSteps id={a.id} allowed={a.allowed_actions} />
        </li>
      ))}
    </ul>
  );
}
