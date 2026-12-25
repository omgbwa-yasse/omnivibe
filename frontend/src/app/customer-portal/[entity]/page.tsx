import type { Metadata } from "next";
import { CreditCard, FileText, LogOut } from "lucide-react";

import { FileViewer } from "@/components/file-viewer";
import { getT } from "@/i18n/server";
import { appName } from "@/lib/nav-labels";

import { payNow, portalData, portalInfo, signOut, type PortalSection } from "./actions";
import { PortalFormBlock } from "./portal-form";
import { SignIn } from "./sign-in";

export const metadata: Metadata = { title: "Espace client", robots: { index: false, follow: false } };

/** Add-on portal — what concerns the signed-in contact in every installed application. */
export default async function CustomerSpace({
  params,
  searchParams,
}: {
  params: Promise<{ entity: string }>;
  searchParams: Promise<{ erreur?: string }>;
}) {
  const { entity: raw } = await params;
  const { erreur } = await searchParams;
  const info = await portalInfo(raw);
  if (!info) {
    return (
      <main className="mx-auto flex min-h-dvh max-w-md items-center p-5">
        <p role="alert" className="card w-full p-6 text-center">
          Cet espace client n&apos;est pas disponible.
        </p>
      </main>
    );
  }
  const entity = Number(raw);
  const data = await portalData(raw);
  if (!data) {
    return (
      <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-4 p-5">
        <section className="card flex flex-col gap-4 p-6" aria-labelledby="portal-title">
          <header>
            <p className="text-sm text-muted">{info.name}</p>
            <h1 id="portal-title" className="text-xl font-semibold">
              Espace client
            </h1>
            {info.welcome && <p className="mt-2 text-sm">{info.welcome}</p>}
          </header>
          <SignIn entity={entity} />
          <p className="text-xs text-muted">
            Pas de mot de passe : un code à usage unique vous est envoyé à chaque connexion.
          </p>
        </section>
      </main>
    );
  }
  const { t } = await getT();
  const money = new Intl.NumberFormat("fr-FR", {
    style: "currency",
    currency: data.entity.currency || "XAF",
    maximumFractionDigits: 0,
  });
  const day = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" });
  const toPay = data.sections.flatMap((s) => s.rows.filter((r) => r.pay).map((r) => ({ ...r, section: s })));
  const fileHref = (s: PortalSection, id: string, field: string) =>
    `/customer-portal/${entity}/file?kind=${encodeURIComponent(s.kind)}&id=${encodeURIComponent(id)}&field=${encodeURIComponent(field)}`;

  return (
    <div className="min-h-dvh bg-canvas">
      <FileViewer enabled />
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-3 p-4">
          <div>
            <p className="text-sm text-muted">{data.entity.name}</p>
            <h1 className="text-lg font-semibold">Bonjour {data.contact.name}</h1>
          </div>
          <form action={signOut}>
            <input type="hidden" name="entity" value={entity} />
            <button type="submit" className="btn-secondary">
              <LogOut className="size-4" aria-hidden /> Se déconnecter
            </button>
          </form>
        </div>
      </header>
      <main className="mx-auto flex max-w-4xl flex-col gap-6 p-4">
        {data.welcome && <p className="card p-4">{data.welcome}</p>}
        {erreur === "paiement" && (
          <p role="alert" className="rounded bg-red-50 p-3 text-sm text-red-800">
            Le paiement en ligne n&apos;a pas pu être lancé. Réessayez ou contactez-nous.
          </p>
        )}
        {toPay.length > 0 && (
          <section className="card p-4" aria-labelledby="topay">
            <h2 id="topay" className="mb-3 flex items-center gap-2 font-semibold">
              <CreditCard className="size-4" aria-hidden /> À payer
            </h2>
            <ul className="divide-y divide-line">
              {toPay.map((r) => (
                <li key={r.id} className="flex flex-wrap items-center gap-3 py-2">
                  <span className="min-w-0 flex-1">
                    {r.title}
                    {r.ref && <span className="block text-xs text-muted">{r.ref}</span>}
                  </span>
                  {(r.due ?? r.amount) && (
                    <span className="font-semibold tabular-nums">{money.format(Number(r.due ?? r.amount))}</span>
                  )}
                  {data.can_pay && (
                    <form action={payNow}>
                      <input type="hidden" name="entity" value={entity} />
                      <input type="hidden" name="payment" value={r.id} />
                      <input type="hidden" name="kind" value={r.section.kind} />
                      <button type="submit" className="btn-primary">
                        Payer
                      </button>
                    </form>
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}
        {data.sections.length === 0 ? (
          <p className="card p-6 text-center text-muted">Rien pour l&apos;instant.</p>
        ) : (
          data.sections.map((s) => (
            <section key={`${s.kind}-${s.title}`} className="card p-4" aria-label={s.title}>
              <h2 className="mb-3 font-semibold">
                {appName(s.module, t, false, s.module)}
                {s.title && <span className="font-normal text-muted"> · {s.title}</span>}
              </h2>
              <ul className="divide-y divide-line">
                {s.rows.map((r) => (
                  <li key={r.id} className="flex flex-wrap items-baseline gap-x-3 gap-y-1 py-2 text-sm">
                    <span className="min-w-0 basis-full font-medium sm:basis-auto sm:flex-1">
                      {r.title}
                      {r.ref && <span className="block text-xs font-normal text-muted">{r.ref}</span>}
                    </span>
                    {r.status && <span className="rounded bg-canvas px-2 py-0.5 text-xs">{r.status}</span>}
                    {r.date && <time dateTime={r.date}>{day.format(new Date(r.date))}</time>}
                    {r.amount && <span className="tabular-nums">{money.format(Number(r.amount))}</span>}
                    {r.files.map((f) => (
                      <a
                        key={f.field}
                        href={fileHref(s, r.id, f.field)}
                        data-viewer
                        data-file-name={f.name}
                        className="inline-flex items-center gap-1 text-brand hover:underline"
                      >
                        <FileText className="size-3.5" aria-hidden /> {f.name}
                      </a>
                    ))}
                  </li>
                ))}
              </ul>
              {s.forms?.map((f) => (
                <PortalFormBlock key={f.id} entity={entity} form={f} />
              ))}
            </section>
          ))
        )}
      </main>
    </div>
  );
}
