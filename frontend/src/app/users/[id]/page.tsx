import { notFound } from "next/navigation";
import { CircleCheck, CircleX } from "lucide-react";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { usersList, userDetail } from "@/lib/core";
import { currentEntity } from "@/lib/entity";
import { originLabel } from "@/lib/nav-labels";

import { accountAction, updateProfile } from "../actions";

/** Module 2 — account sheet: profile, actions (F01) and effective rights (F04). */
export default async function UserPage({ params }: { params: Promise<{ id: string }> }) {
  const id = Number((await params).id);
  if (!Number.isInteger(id)) notFound();
  const { t, locale } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let user: Awaited<ReturnType<typeof userDetail>>;
  let can: string[] = [];
  try {
    user = await userDetail(entity.id, id);
    can = (await usersList(entity.id).catch(() => ({ can: [] as string[] }))).can;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const manage = can.includes("users.manage_accounts");
  const hidden = (
    <>
      <input type="hidden" name="id" value={user.id} />
      <input type="hidden" name="entity_id" value={entity.id} />
    </>
  );

  return (
    <>
      <ControlPanel crumbs={[{ label: t("users.title"), href: "/users" }, { label: user.name }]} />
      <div className="p-4">
        <article className="card flex flex-col gap-6 p-6">
          <header className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-medium">{user.name}</h1>
            <span className="font-mono text-muted">{user.username}</span>
            {user.is_active ? (
              <Badge tone="success">{t("users.active")}</Badge>
            ) : (
              <Badge tone="danger">{t("users.inactive")}</Badge>
            )}
            {user.two_factor && <Badge tone="info">{t("users.twoFactor")}</Badge>}
            {user.is_superuser && <Badge tone="brand">{t("users.admin")}</Badge>}
          </header>

          {manage && (
            <section className="flex flex-col gap-3">
              <h2 className="text-lg font-medium">{t("users.profile")}</h2>
              <SubmitForm action={updateProfile} tone="secondary" label={t("common.save")}>
                {hidden}
                <Field name="first_name" label={t("users.firstName")} defaultValue={user.first_name} />
                <Field name="last_name" label={t("users.lastName")} defaultValue={user.last_name} />
                <Field name="email" type="email" label={t("users.email")} defaultValue={user.email} />
              </SubmitForm>
              <SubmitForm action={accountAction} tone="secondary" label={t("users.setPassword")}>
                {hidden}
                <input type="hidden" name="action" value="password" />
                <Field
                  name="password"
                  type="password"
                  label={t("users.newPassword")}
                  autoComplete="new-password"
                  required
                />
              </SubmitForm>
              <SubmitForm
                action={accountAction}
                tone="secondary"
                label={user.is_active ? t("users.deactivate") : t("users.reactivate")}
              >
                {hidden}
                <input type="hidden" name="action" value={user.is_active ? "deactivate" : "reactivate"} />
              </SubmitForm>
            </section>
          )}

          <section>
            <h2 className="mb-2 text-lg font-medium">{t("users.positions")}</h2>
            {user.rights.positions.length === 0 ? (
              <p className="text-muted">{t("users.noPositionHeld")}</p>
            ) : (
              <ul className="flex flex-col gap-1">
                {user.rights.positions.map((p) => (
                  <li key={`${p.id}-${p.kind}`}>
                    {p.title} — <span className="text-muted">{p.unit}</span>
                    {p.kind === "interim" && (
                      <span className="ms-2">
                        <Badge tone="info">{t("org.interim")}</Badge>
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section>
            <h2 className="mb-2 text-lg font-medium">{t("users.effective")}</h2>
            {user.rights.is_superuser && <p className="mb-2 text-sm text-muted">{t("users.superuserHint")}</p>}
            {user.rights.permissions.length === 0 ? (
              <p className="text-muted">{t("users.noRights")}</p>
            ) : (
              <ul className="grid gap-1 sm:grid-cols-2">
                {user.rights.permissions.map((p) => (
                  <li key={p.permission} className="flex items-center gap-2 font-mono text-sm">
                    {p.allowed ? (
                      <CircleCheck className="size-4 text-success" aria-label={t("users.allowed")} />
                    ) : (
                      <CircleX className="size-4 text-danger" aria-label={t("users.denied")} />
                    )}
                    {p.permission}
                    {p.scopes.some((s) => s.unit_id !== null) && <Badge>{t("users.unitScope")}</Badge>}
                    {p.origins?.length ? (
                      <span className="font-sans text-xs text-muted">
                        ← {p.origins.map((o) => originLabel(o, t, locale === "en")).join(", ")}
                      </span>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </article>
      </div>
    </>
  );
}
