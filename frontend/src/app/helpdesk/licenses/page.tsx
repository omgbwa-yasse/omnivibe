import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { licenses, type LicenseRow } from "@/lib/helpdesk";
import { formatDate } from "@/lib/labels";

import { HelpdeskTabs } from "../tabs";
import { LicenseForm, SeatForm } from "./forms";
import { DialogSlot } from "@/components/dialog-slot";
import { releaseSeat } from "../actions";
import { SubmitForm } from "@/components/submit-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("helpdesk.tabs.licenses") };
}

/** F12, R04 — licences, seats used / bought (ISO/IEC 19770-1), expiry. */
export default async function LicensesPage() {
  const { t, intl } = await getT();
  let rows: LicenseRow[] = [];
  let entityId = 0;
  let members: Member[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    rows = (await licenses(entity.id)).data;
    members = await entityMembers(entity.id).catch(() => []);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("helpdesk.title"), href: "/helpdesk" }, { label: t("helpdesk.tabs.licenses") }]}
      />
      <HelpdeskTabs current="licenses" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("helpdesk.license.new")}>
          <LicenseForm entityId={entityId} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        {rows.length === 0 ? (
          <div className="card h-fit">
            <EmptyState title={t("helpdesk.license.empty")} />
          </div>
        ) : (
          <ul className="card h-fit divide-y divide-line">
            {rows.map((l) => {
              const over = l.kind !== "site" && l.used > l.seats;
              return (
                <li key={l.id} className="flex flex-col gap-2 px-4 py-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-medium">
                        {l.software_name}
                        {l.publisher && <span className="text-muted"> · {l.publisher}</span>}
                      </p>
                      <p className="text-sm text-muted">
                        {t(`helpdesk.license.kind.${l.kind}`)} ·{" "}
                        {l.kind === "site" ? t("helpdesk.license.unlimited") : `${l.used} / ${l.seats}`}
                        {l.expires_on && ` · ${t("helpdesk.license.expires")} ${formatDate(l.expires_on, intl)}`}
                      </p>
                      {l.license_key && <p className="font-mono text-xs break-all">{l.license_key}</p>}
                    </div>
                    {l.expired ? (
                      <Badge tone="danger">{t("helpdesk.license.expired")}</Badge>
                    ) : over ? (
                      <Badge tone="danger">{t("helpdesk.license.overused")}</Badge>
                    ) : null}
                  </div>
                  {l.seats_detail.length > 0 && (
                    <ul className="flex flex-wrap gap-2 text-sm" aria-label={t("helpdesk.license.holders")}>
                      {l.seats_detail.map((seat) => (
                        <li key={seat.id} className="flex items-center gap-1 rounded-md border border-line ps-2">
                          <span>{seat.user ?? seat.asset}</span>
                          <SubmitForm
                            action={releaseSeat}
                            tone="secondary"
                            inline
                            label={t("helpdesk.license.release")}
                          >
                            <input type="hidden" name="license_id" value={l.id} />
                            <input type="hidden" name="id" value={seat.id} />
                          </SubmitForm>
                        </li>
                      ))}
                    </ul>
                  )}
                  {l.kind !== "per_device" && <SeatForm id={l.id} members={members} />}
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </>
  );
}
