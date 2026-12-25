import type { Metadata } from "next";
import Link from "next/link";
import { KeyRound, ShieldCheck, UserPlus } from "lucide-react";

import { Field, Select } from "@/components/form";
import { DialogSlot } from "@/components/dialog-slot";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { orgTree, usersList, type UserRow } from "@/lib/core";
import { currentEntity } from "@/lib/entity";

import { createUser } from "./actions";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("users.title") };
}

/** Module 2 — accounts of the current entity (F01). */
export default async function UsersPage({ searchParams }: { searchParams: Promise<{ q?: string; offset?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let page: { data: UserRow[]; total: number; can: string[] };
  let positions: { value: number; label: string }[] = [];
  try {
    page = await usersList(entity.id, sp.q ?? "", Number(sp.offset ?? 0) || 0);
    const tree = await orgTree(entity.id).catch(() => null);
    positions = (tree?.units ?? []).flatMap((u) =>
      u.positions.map((p) => ({ value: p.id, label: `${p.title} — ${u.name}` })),
    );
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const canCreate = page.can.includes("users.manage_accounts");
  const when = new Intl.DateTimeFormat(intl, { dateStyle: "medium", timeStyle: "short" });

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("users.title") }]}
        actions={
          <Link href="/users/rights" className="btn-secondary">
            <KeyRound className="size-4" aria-hidden /> {t("users.rights")}
          </Link>
        }
      >
        <form className="flex gap-2" role="search">
          <label htmlFor="q" className="sr-only">
            {t("common.search")}
          </label>
          <input id="q" name="q" defaultValue={sp.q} className="input" placeholder={t("users.searchHint")} />
        </form>
      </ControlPanel>
      <div className="p-4">
        {canCreate && (
          <div className="mb-4">
            <DialogSlot label={t("users.new")} tone="primary">
              <div className="mt-3">
                <SubmitForm
                  action={createUser}
                  className="grid gap-3 sm:grid-cols-2"
                  label={
                    <>
                      <UserPlus className="size-4" aria-hidden /> {t("users.create")}
                    </>
                  }
                >
                  <input type="hidden" name="entity_id" value={entity.id} />
                  <Field name="username" label={t("users.username")} required autoComplete="off" />
                  <Field
                    name="password"
                    type="password"
                    label={t("users.password")}
                    required
                    autoComplete="new-password"
                  />
                  <Field name="first_name" label={t("users.firstName")} />
                  <Field name="last_name" label={t("users.lastName")} />
                  <Field name="email" type="email" label={t("users.email")} />
                  <Select
                    name="position_id"
                    label={t("users.position")}
                    placeholder={t("users.noPosition")}
                    options={positions}
                    hint={t("users.positionHint")}
                  />
                </SubmitForm>
              </div>
            </DialogSlot>
          </div>
        )}
        {page.data.length === 0 ? (
          <EmptyState title={t("users.empty")} />
        ) : (
          <table className="w-full rounded border border-line bg-surface text-sm">
            <thead className="text-start text-muted">
              <tr>
                <th className="p-2 text-start">{t("users.name")}</th>
                <th className="p-2 text-start">{t("users.username")}</th>
                <th className="p-2 text-start">{t("users.email")}</th>
                <th className="p-2 text-start">{t("users.status")}</th>
                <th className="p-2 text-start">{t("users.lastLogin")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {page.data.map((u) => (
                <tr key={u.id}>
                  <td className="p-2">
                    <Link href={`/users/${u.id}`} className="text-brand hover:underline">
                      {u.name}
                    </Link>
                    {u.is_superuser && (
                      <span className="ms-2">
                        <Badge tone="brand">{t("users.admin")}</Badge>
                      </span>
                    )}
                  </td>
                  <td className="p-2 font-mono">{u.username}</td>
                  <td className="p-2">{u.email}</td>
                  <td className="p-2">
                    {u.is_active ? (
                      <Badge tone="success">{t("users.active")}</Badge>
                    ) : (
                      <Badge tone="danger">{t("users.inactive")}</Badge>
                    )}
                    {u.two_factor && (
                      <ShieldCheck className="ms-2 inline size-4 text-success" aria-label={t("users.twoFactor")} />
                    )}
                  </td>
                  <td className="p-2 text-muted">{u.last_login ? when.format(new Date(u.last_login)) : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <p className="mt-2 text-sm text-muted">{t("users.count", { count: page.total })}</p>
      </div>
    </>
  );
}
