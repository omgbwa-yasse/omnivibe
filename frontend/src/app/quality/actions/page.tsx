import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { qualityActions, type ActionRow } from "@/lib/quality";

import { ActionList } from "../action-list";
import { FreeActionForm } from "../forms";
import { QualityTabs } from "../tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("quality.tabs.actions") };
}

type Search = { scope?: "to_verify" | "all"; state?: "done" };

/** F06, F07 — my actions, actions to verify (RG04: never one's own), preventive / improvement actions. */
export default async function ActionsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: ActionRow[] = [];
  let entityId = 0;
  let members: Member[] = [];
  const scope = sp.scope ?? "mine";
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const list = await qualityActions({
      entity: entity.id,
      scope: scope === "all" ? undefined : scope,
      state: sp.state ?? "open",
      limit: 200,
    });
    rows = list.data;
    members = await entityMembers(entity.id).catch(() => []);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/quality/actions?${p}`;
  };
  return (
    <>
      <ControlPanel crumbs={[{ label: t("quality.title"), href: "/quality" }, { label: t("quality.tabs.actions") }]} />
      <QualityTabs current="actions" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("quality.freeAction")} hint={t("quality.freeActionHint")}>
          <FreeActionForm entityId={entityId} members={members.map((m) => ({ value: m.id, label: m.name }))} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap gap-2">
            <nav
              aria-label={t("quality.scope.label")}
              className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
            >
              {(["mine", "to_verify", "all"] as const).map((s) => (
                <Link key={s} href={href({ scope: s === "mine" ? undefined : s })} className={chip(scope === s)}>
                  {t(`quality.actionScope.${s}`)}
                </Link>
              ))}
            </nav>
            <nav aria-label={t("quality.state")} className="flex gap-1 rounded-lg border border-line bg-surface p-0.5">
              <Link href={href({ state: undefined })} className={chip(!sp.state)}>
                {t("quality.open")}
              </Link>
              <Link href={href({ state: "done" })} className={chip(sp.state === "done")}>
                {t("quality.finished")}
              </Link>
            </nav>
          </div>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("quality.noActions")} />
            </div>
          ) : (
            <div className="card px-4">
              <ActionList rows={rows} t={t} intl={intl} showNc />
            </div>
          )}
        </div>
      </div>
    </>
  );
}
