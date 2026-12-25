import type { Metadata } from "next";
import { Plus, Trash2 } from "lucide-react";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { grantsList, orgTree, permissionCatalog, usersList, type GrantRow, type PermissionRow } from "@/lib/core";
import { currentEntity } from "@/lib/entity";
import { originLabel } from "@/lib/nav-labels";

import { addGrant, removeGrant } from "../actions";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("users.rights") };
}

/** Module 2 — rights given in the current entity, grouped by position or person (F03). */
export default async function RightsPage() {
  const { t, locale } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let grants: { data: GrantRow[]; can: string[] };
  let catalog: PermissionRow[];
  let positions: { value: number; label: string }[] = [];
  let people: { value: number; label: string }[] = [];
  try {
    [grants, catalog] = await Promise.all([grantsList(entity.id), permissionCatalog()]);
    const tree = await orgTree(entity.id).catch(() => null);
    positions = (tree?.units ?? []).flatMap((u) =>
      u.positions.map((p) => ({ value: p.id, label: `${p.title} — ${u.name}` })),
    );
    people = (await usersList(entity.id).catch(() => ({ data: [] }))).data.map((u) => ({ value: u.id, label: u.name }));
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const canGrant = grants.can.includes("users.manage_grants");
  const groups = new Map<string, GrantRow[]>();
  for (const g of grants.data) {
    const key = g.position ? `${g.position.title} — ${g.position.unit}` : `${g.user?.name} (${t("users.direct")})`;
    groups.set(key, [...(groups.get(key) ?? []), g]);
  }
  const permOptions = catalog.map((p) => ({
    value: p.permission,
    label: `${p.permission}${p.description ? ` — ${p.description}` : ""}`,
  }));

  return (
    <>
      <ControlPanel crumbs={[{ label: t("users.title"), href: "/users" }, { label: t("users.rights") }]} />
      <div className="p-4">
        {canGrant && (
          <section className="card mb-4 p-4">
            <h2 className="mb-1 font-medium">{t("users.addGrant")}</h2>
            <p className="mb-3 text-sm text-muted">{t("users.grantHint")}</p>
            <SubmitForm
              action={addGrant}
              className="grid gap-3 sm:grid-cols-2"
              label={
                <>
                  <Plus className="size-4" aria-hidden /> {t("users.give")}
                </>
              }
            >
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                name="permission"
                label={t("users.permission")}
                options={permOptions}
                required
                className="sm:col-span-2"
              />
              <Select name="position_id" label={t("users.position")} placeholder="—" options={positions} />
              <Select picker name="user_id" label={t("users.orPerson")} placeholder="—" options={people} />
              <Select
                name="scope"
                label={t("users.scope")}
                options={[
                  { value: "entity", label: t("users.scopeEntity") },
                  { value: "unit", label: t("users.scopeUnit") },
                ]}
              />
              <label className="flex items-center gap-2 self-end text-sm">
                <input type="checkbox" name="deny" /> {t("users.deny")}
              </label>
              <Field name="valid_from" type="date" label={t("users.validFrom")} />
              <Field name="valid_until" type="date" label={t("users.validUntil")} />
            </SubmitForm>
          </section>
        )}
        {groups.size === 0 ? (
          <EmptyState title={t("users.noGrants")} />
        ) : (
          [...groups.entries()].map(([who, rows]) => (
            <section key={who} className="card mb-3 p-4">
              <h2 className="mb-2 font-medium">{who}</h2>
              <ul className="divide-y divide-line">
                {rows.map((g) => (
                  <li key={g.id} className="flex flex-wrap items-center gap-2 py-1.5 text-sm">
                    <span className="font-mono">{g.permission}</span>
                    {g.deny && <Badge tone="danger">{t("users.denied")}</Badge>}
                    {g.scope === "unit" && <Badge>{t("users.unitScope")}</Badge>}
                    {g.profile && <Badge>{originLabel(g.profile, t, locale === "en")}</Badge>}
                    {(g.valid_from || g.valid_until) && (
                      <span className="text-muted">
                        {g.valid_from ?? "…"} → {g.valid_until ?? "…"}
                      </span>
                    )}
                    {canGrant && (
                      <div className="ms-auto">
                        <SubmitForm
                          action={removeGrant}
                          tone="secondary"
                          confirm={t("users.removeConfirm")}
                          label={<Trash2 className="size-4" aria-label={t("users.remove")} />}
                        >
                          <input type="hidden" name="id" value={g.id} />
                        </SubmitForm>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          ))
        )}
      </div>
    </>
  );
}
