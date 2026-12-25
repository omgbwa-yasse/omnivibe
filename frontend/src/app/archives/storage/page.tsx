import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, Check, CloudOff, HardDrive, X } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { archivesPermissions, archivesStorage, type StorageState } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDateTime } from "@/lib/labels";

import { StorageForm, StorageTools } from "./storage-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("archives.storage.title") };
}

/** Where the files of the entity are stored (extension point `storage_providers`). */
export default async function StoragePage() {
  const { t, intl, timeZone } = await getT();
  let entityId = 0;
  let state: StorageState;
  let canManage = false;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const [storage, perms] = await Promise.all([archivesStorage(entity.id), archivesPermissions(entity.id)]);
    state = storage;
    canManage = perms.manage_storage;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }

  const active = state.configs.find((c) => c.provider === state.active);
  const activeLabel = state.providers.find((p) => p.name === state.active)?.label ?? t("archives.storage.local");

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("archives.title"), href: "/archives" },
          { label: t("archives.plan.title"), href: "/archives/plan" },
          { label: t("archives.storage.title") },
        ]}
      />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_320px]">
        <div className="flex flex-col gap-4">
          <section className="card p-6" aria-labelledby="storage">
            <h1 id="storage" className="text-xl font-medium">
              {t("archives.storage.title")}
            </h1>
            <p className="mt-1 text-sm text-muted">{t("archives.storage.intro")}</p>
            <p className="mt-2 rounded bg-brand-subtle px-3 py-2 text-sm">
              {t("archives.storage.multiNas")}{" "}
              <Link href="/settings/stockage" className="font-medium text-brand underline">
                {t("archives.storage.multiNasLink")}
              </Link>
            </p>
            <p className="mt-4 flex flex-wrap items-center gap-2 text-sm">
              {state.active === "local" ? (
                <HardDrive className="size-4 text-muted" aria-hidden />
              ) : (
                <CloudOff className="size-4 text-muted" aria-hidden />
              )}
              <span className="font-medium">{t("archives.storage.active")}</span>
              <span>{activeLabel}</span>
              {active && (
                <Badge tone={active.last_check_ok ? "success" : "danger"}>
                  {active.last_check_ok ? t("archives.storage.statusOk") : t("archives.storage.statusFailed")}
                </Badge>
              )}
            </p>
            {active?.last_error && (
              <p className="mt-2 rounded-md bg-danger-subtle p-2 text-sm text-danger-text dark:bg-danger/20 dark:text-red-200">
                {active.last_error}
              </p>
            )}
            {active?.last_check_at && (
              <p className="mt-2 text-xs text-muted">
                {t("archives.storage.lastCheck")} {formatDateTime(active.last_check_at, intl, timeZone)}
              </p>
            )}
          </section>

          {canManage ? (
            <StorageForm entityId={entityId} state={state} />
          ) : (
            <section className="card p-6" aria-labelledby="configs">
              <h2 id="configs" className="mb-3 font-medium">
                {t("archives.storage.configs")}
              </h2>
              <p className="mb-3 text-sm text-muted">{t("archives.storage.readOnly")}</p>
              {state.configs.length === 0 ? (
                <p className="text-sm text-muted">{t("archives.storage.noConfig")}</p>
              ) : (
                <ul className="divide-y divide-line text-sm">
                  {state.configs.map((c) => (
                    <li key={c.provider} className="flex items-center gap-2 py-2">
                      {c.is_active ? (
                        <Check className="size-4 text-success-text dark:text-green-300" aria-hidden />
                      ) : (
                        <X className="size-4 text-muted" aria-hidden />
                      )}
                      {state.providers.find((p) => p.name === c.provider)?.label ?? c.provider}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}
        </div>

        <div className="flex flex-col gap-4">
          <section className="card p-4" aria-labelledby="tools">
            <h2 id="tools" className="mb-3 font-medium">
              {t("archives.storage.tools")}
            </h2>
            {canManage ? (
              <StorageTools entityId={entityId} active={state.active} />
            ) : (
              <p className="text-sm text-muted">{t("archives.storage.readOnly")}</p>
            )}
          </section>
          <section className="card p-4 text-sm" aria-labelledby="notes">
            <h2 id="notes" className="mb-2 font-medium">
              {t("archives.storage.notes")}
            </h2>
            <ul className="list-disc space-y-1 ps-5 text-muted">
              <li>{t("archives.storage.noteVersions")}</li>
              <li>{t("archives.storage.noteSecrets")}</li>
              <li>{t("archives.storage.noteCluster")}</li>
            </ul>
            <Link href="/archives/plan" className="mt-3 inline-flex items-center gap-1 text-brand hover:underline">
              <ArrowLeft className="size-3.5" aria-hidden /> {t("archives.plan.title")}
            </Link>
          </section>
        </div>
      </div>
    </>
  );
}
