import type { Metadata } from "next";
import Link from "next/link";
import { Archive, ArchiveRestore, Briefcase, FolderTree, KeyRound, Plus, UserMinus, UserPlus, X } from "lucide-react";

import { Field, Select } from "@/components/form";
import { DialogSlot } from "@/components/dialog-slot";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { orgTree, usersList, type OrgTree, type UnitNode, type UserRow } from "@/lib/core";
import { request } from "@/lib/api";
import { appName as nameOfApp } from "@/lib/nav-labels";
import { currentEntity } from "@/lib/entity";

import { assignProfile, unassignProfile } from "../users/profile-actions";

import { assign, createPosition, createUnit, endAssignment, toggleArchive, updateUnit } from "./actions";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("org.title") };
}

/** Module 1 — organisation chart of the current entity: units, positions, holders (F01–F03). */
export default async function OrganizationPage({ searchParams }: { searchParams: Promise<{ archived?: string }> }) {
  const archived = (await searchParams).archived === "true";
  const { t, intl } = await getT();
  let tree: OrgTree;
  let people: UserRow[] = [];
  type ProfileRef = { id: number; module: string; label: string; level: string };
  type AppProfiles = { module: string; label: string; profiles: ProfileRef[] };
  type Held = { id: number; scope: string; position: { id: number }; profile: ProfileRef };
  let apps: AppProfiles[] = [];
  let held: Held[] = [];
  let canGrant = false;
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  try {
    tree = await orgTree(entity.id, archived);
    people = (await usersList(entity.id).catch(() => ({ data: [] as UserRow[] }))).data;
    // F05 (module 2): the applications and profiles each position holds.
    const [p, h] = await Promise.all([
      request<{ data: AppProfiles[]; can: string[] }>("GET", `/access-profiles?entity=${entity.id}`).catch(() => null),
      request<{ data: Held[] }>("GET", `/profile-assignments?entity=${entity.id}`).catch(() => null),
    ]);
    apps = p?.data ?? [];
    canGrant = p?.can.includes("users.manage_grants") ?? false;
    held = h?.data ?? [];
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const manage = tree.can.includes("organizations.manage_structure");
  const canAssign = tree.can.includes("organizations.manage_assignments");
  const day = new Intl.DateTimeFormat(intl, { dateStyle: "medium" });
  const children = (parent: number | null) => tree.units.filter((u) => u.parent_id === parent);
  const unitOptions = tree.units.filter((u) => u.is_active).map((u) => ({ value: u.id, label: u.name }));
  const peopleOptions = people
    .filter((p) => p.is_active)
    .map((p) => ({ value: p.id, label: `${p.name} (${p.username})` }));

  const appName = (module: string) =>
    nameOfApp(module, t, intl.startsWith("en"), apps.find((a) => a.module === module)?.label ?? module);
  const profileOptions = apps
    .flatMap((a) => a.profiles.map((p) => ({ value: p.id, label: `${appName(a.module)} — ${p.label}` })))
    .sort((x, y) => x.label.localeCompare(y.label, "fr"));

  const renderUnit = (u: UnitNode, depth: number): React.ReactNode => (
    <li key={u.id} className={depth ? "ms-4 border-s border-line ps-4" : ""}>
      <section className="card my-2 p-4" aria-labelledby={`unit-${u.id}`}>
        <header className="flex flex-wrap items-center gap-2">
          <FolderTree className="size-4 text-muted" aria-hidden />
          <h2 id={`unit-${u.id}`} className="font-medium">
            {u.name}
          </h2>
          {u.code && <Badge>{u.code}</Badge>}
          {!u.is_active && <Badge tone="warning">{t("org.archived")}</Badge>}
          {manage && (
            <div className="ms-auto">
              <SubmitForm
                action={toggleArchive}
                tone="secondary"
                confirm={u.is_active ? t("org.archiveConfirm") : false}
                label={
                  u.is_active ? (
                    <>
                      <Archive className="size-4" aria-hidden /> {t("org.archive")}
                    </>
                  ) : (
                    <>
                      <ArchiveRestore className="size-4" aria-hidden /> {t("org.restore")}
                    </>
                  )
                }
              >
                <input type="hidden" name="kind" value="unit" />
                <input type="hidden" name="id" value={u.id} />
                <input type="hidden" name="action" value={u.is_active ? "archive" : "restore"} />
              </SubmitForm>
            </div>
          )}
        </header>

        <ul className="mt-3 divide-y divide-line">
          {u.positions.map((p) => (
            <li key={p.id} className="py-2">
              <div className="flex flex-wrap items-center gap-2">
                <Briefcase className="size-4 text-muted" aria-hidden />
                <span className="font-medium">{p.title}</span>
                {!p.is_active && <Badge tone="warning">{t("org.archived")}</Badge>}
                {p.assignments.length === 0 && <span className="text-sm text-muted">{t("org.vacant")}</span>}
                {manage && p.is_active && p.assignments.length === 0 && (
                  <div className="ms-auto">
                    <SubmitForm action={toggleArchive} tone="secondary" label={t("org.archive")}>
                      <input type="hidden" name="kind" value="position" />
                      <input type="hidden" name="id" value={p.id} />
                      <input type="hidden" name="action" value="archive" />
                    </SubmitForm>
                  </div>
                )}
              </div>
              <ul className="ms-6 mt-1 flex flex-col gap-1 text-sm">
                {p.assignments.map((a) => (
                  <li key={a.id} className="flex flex-wrap items-center gap-2">
                    <Link href={`/users/${a.user.id}`} className="text-brand hover:underline">
                      {a.user.name}
                    </Link>
                    {a.kind === "interim" && <Badge tone="info">{t("org.interim")}</Badge>}
                    {!a.active && <Badge>{t("org.upcoming")}</Badge>}
                    <span className="text-muted">
                      {t("org.since", { date: day.format(new Date(a.starts_on)) })}
                      {a.ends_on && ` — ${t("org.until", { date: day.format(new Date(a.ends_on)) })}`}
                    </span>
                    {canAssign && (
                      <SubmitForm
                        action={endAssignment}
                        tone="secondary"
                        confirm={t("org.endConfirm")}
                        label={<UserMinus className="size-4" aria-label={t("org.end")} />}
                      >
                        <input type="hidden" name="id" value={a.id} />
                      </SubmitForm>
                    )}
                  </li>
                ))}
              </ul>
              {(held.some((x) => x.position.id === p.id) || (canGrant && p.is_active)) && (
                <div className="ms-6 mt-2 flex flex-wrap items-center gap-1.5 text-sm">
                  <KeyRound
                    className="size-4 text-muted"
                    aria-label={t("org.apps", { defaultValue: "Applications et profils" })}
                  />
                  {held
                    .filter((x) => x.position.id === p.id)
                    .map((x) => (
                      <span
                        key={x.id}
                        className="inline-flex items-center gap-1 rounded-full bg-brand-subtle px-2 py-0.5 text-xs text-brand"
                      >
                        {appName(x.profile.module)} · {x.profile.label}
                        {x.scope === "unit" && <span className="opacity-70">({u.name})</span>}
                        {canGrant && (
                          <SubmitForm
                            action={unassignProfile}
                            tone="secondary"
                            inline
                            confirm={`Retirer « ${appName(x.profile.module)} · ${x.profile.label} » du poste ${p.title} ?`}
                            className="inline-flex"
                            label={<X className="size-3" aria-label="Retirer" />}
                          >
                            <input type="hidden" name="id" value={x.id} />
                          </SubmitForm>
                        )}
                      </span>
                    ))}
                  {canGrant && p.is_active && profileOptions.length > 0 && (
                    <DialogSlot label="+ Application" tone="secondary">
                      <SubmitForm
                        action={assignProfile}
                        label={
                          <>
                            <KeyRound className="size-4" aria-hidden /> Donner le profil
                          </>
                        }
                      >
                        <input type="hidden" name="position_id" value={p.id} />
                        <Select
                          id={`profile-${p.id}`}
                          name="profile_id"
                          label="Application et profil"
                          options={profileOptions}
                          required
                        />
                        <Select
                          id={`scope-${p.id}`}
                          name="scope"
                          label="Portée"
                          options={[
                            { value: "entity", label: "Toute l'entité" },
                            { value: "unit", label: `Son unité seulement (${u.name})` },
                          ]}
                        />
                      </SubmitForm>
                    </DialogSlot>
                  )}
                </div>
              )}
              {canAssign && p.is_active && peopleOptions.length > 0 && (
                <div className="ms-6 mt-2">
                  <DialogSlot label={t("org.assign")} tone="secondary">
                    <SubmitForm
                      action={assign}
                      label={
                        <>
                          <UserPlus className="size-4" aria-hidden /> {t("org.assign")}
                        </>
                      }
                    >
                      <input type="hidden" name="position_id" value={p.id} />
                      <Select
                        picker
                        id={`user-${p.id}`}
                        name="user_id"
                        label={t("org.person")}
                        options={peopleOptions}
                        required
                      />
                      <Select
                        id={`kind-${p.id}`}
                        name="kind"
                        label={t("org.kind")}
                        options={[
                          { value: "regular", label: t("org.regular") },
                          { value: "interim", label: t("org.interim") },
                        ]}
                      />
                      <Field id={`start-${p.id}`} name="starts_on" type="date" label={t("org.startsOn")} />
                      <Field
                        id={`end-${p.id}`}
                        name="ends_on"
                        type="date"
                        label={t("org.endsOn")}
                        hint={t("org.interimHint")}
                      />
                    </SubmitForm>
                  </DialogSlot>
                </div>
              )}
            </li>
          ))}
        </ul>
        {manage && u.is_active && (
          <div className="mt-3">
            <DialogSlot label={t("org.manageUnit")} tone="secondary">
              <div className="mt-2 flex flex-col gap-3">
                <SubmitForm
                  action={createPosition}
                  label={
                    <>
                      <Plus className="size-4" aria-hidden /> {t("org.newPosition")}
                    </>
                  }
                >
                  <input type="hidden" name="unit_id" value={u.id} />
                  <Field id={`title-${u.id}`} name="title" label={t("org.positionTitle")} required />
                </SubmitForm>
                <SubmitForm action={updateUnit} tone="secondary" label={t("common.save")}>
                  <input type="hidden" name="id" value={u.id} />
                  <Field id={`name-${u.id}`} name="name" label={t("org.unitName")} defaultValue={u.name} required />
                  <Field id={`code-${u.id}`} name="code" label={t("org.code")} defaultValue={u.code} />
                  <Select
                    id={`parent-${u.id}`}
                    name="parent_id"
                    label={t("org.parent")}
                    placeholder={t("org.root")}
                    defaultValue={u.parent_id ?? ""}
                    options={unitOptions.filter((o) => o.value !== u.id)}
                  />
                </SubmitForm>
              </div>
            </DialogSlot>
          </div>
        )}
      </section>
      {children(u.id).length > 0 && <ul>{children(u.id).map((c) => renderUnit(c, depth + 1))}</ul>}
    </li>
  );

  // Units whose parent is hidden (archived filter) are shown at the root.
  const ids = new Set(tree.units.map((u) => u.id));
  const roots = tree.units.filter((u) => u.parent_id === null || !ids.has(u.parent_id));

  return (
    <>
      <ControlPanel crumbs={[{ label: t("org.title") }]}>
        <Link
          href={archived ? "/organization" : "/organization?archived=true"}
          className="text-sm text-brand hover:underline"
        >
          {archived ? t("org.hideArchived") : t("org.showArchived")}
        </Link>
      </ControlPanel>
      <div className="p-4">
        {manage && (
          <section className="card mb-4 p-4">
            <h2 className="mb-2 font-medium">{t("org.newUnit")}</h2>
            <SubmitForm
              action={createUnit}
              label={
                <>
                  <Plus className="size-4" aria-hidden /> {t("org.create")}
                </>
              }
            >
              <input type="hidden" name="entity_id" value={entity.id} />
              <Field name="name" label={t("org.unitName")} required />
              <Field name="code" label={t("org.code")} />
              <Select name="parent_id" label={t("org.parent")} placeholder={t("org.root")} options={unitOptions} />
            </SubmitForm>
          </section>
        )}
        {roots.length === 0 ? <EmptyState title={t("org.empty")} /> : <ul>{roots.map((u) => renderUnit(u, 0))}</ul>}
      </div>
    </>
  );
}
