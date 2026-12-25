import { getT } from "@/i18n/server";
import { currentReader } from "@/lib/portal";

import { CancelButton, LoginForm, LogoutButton, RegisterForm } from "./forms";

export default async function ReaderSpace({ params }: { params: Promise<{ entity: string }> }) {
  const { entity } = await params;
  const { t } = await getT();
  const me = await currentReader(entity);
  if (!me)
    return (
      <div className="grid gap-6 md:grid-cols-2">
        <section className="card p-5">
          <h1 className="mb-3 text-lg font-medium">{t("portal.signIn")}</h1>
          <LoginForm entity={entity} />
        </section>
        <section className="card p-5">
          <h2 className="mb-1 text-lg font-medium">{t("portal.register")}</h2>
          <p className="mb-3 text-sm text-muted">{t("portal.registerHelp")}</p>
          <RegisterForm entity={entity} />
        </section>
      </div>
    );
  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-wrap items-center gap-3">
        <div className="me-auto">
          <h1 className="text-lg font-medium">{me.full_name}</h1>
          <p className="text-sm text-muted">
            {me.status_label}
            {me.card_number && ` · ${t("portal.card")} ${me.card_number}`}
            {me.valid_until && ` · ${t("portal.validUntil")} ${me.valid_until}`}
          </p>
        </div>
        <LogoutButton entity={entity} />
      </header>
      {me.status !== "active" && <p className="card p-4 text-sm">{t("portal.notActive")}</p>}
      <section>
        <h2 className="mb-2 font-medium">{t("portal.myRequests")}</h2>
        {me.requests.length === 0 ? (
          <p className="text-sm text-muted">{t("portal.noRequest")}</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {me.requests.map((r) => (
              <li key={r.id} className="card flex flex-wrap items-center gap-3 p-3 text-sm">
                <div className="me-auto">
                  <p className="font-medium">
                    {r.reference_code} — {r.unit}
                  </p>
                  <p className="text-xs text-muted">
                    {r.kind_label}
                    {r.wanted_on ? ` · ${r.wanted_on}` : ""} · {r.status_label}
                    {r.number ? ` · ${r.number}` : ""}
                    {r.reason && r.status === "refused" ? ` · ${r.reason}` : ""}
                  </p>
                </div>
                {r.status === "submitted" && <CancelButton entity={entity} id={r.id} />}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
