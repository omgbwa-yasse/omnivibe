import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { STATUS_TONE, fieldRefs, myDay, type FieldRefs, type InterventionDetail } from "@/lib/field";
import { formatDate } from "@/lib/labels";

import { ActionPanel } from "../panel";
import { OfflineBar } from "../offline";
import { FieldTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("field.tabs.my") };
}

/** F06 — the technician's day, built for a phone: address, call, go, arrive, finish. */
export default async function MyDayPage({ searchParams }: { searchParams: Promise<{ day?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: InterventionDetail[] = [];
  let day = "";
  let refs: FieldRefs;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const [d, r] = await Promise.all([myDay(sp.day), fieldRefs(entity.id)]);
    rows = d.data;
    day = d.day;
    refs = r;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const time = (s: string | null) =>
    s ? new Intl.DateTimeFormat(intl, { hour: "2-digit", minute: "2-digit" }).format(new Date(s)) : "";
  const shift = (n: number) => {
    const d = new Date(`${day}T12:00:00Z`);
    d.setUTCDate(d.getUTCDate() + n);
    return d.toISOString().slice(0, 10);
  };
  return (
    <>
      <ControlPanel crumbs={[{ label: t("field.title"), href: "/field" }, { label: t("field.tabs.my") }]} />
      <FieldTabs current="my" />
      <div className="mx-auto flex w-full max-w-2xl flex-col gap-4 p-4">
        <OfflineBar />
        <div className="flex items-center gap-2">
          <Link href={`/field/my?day=${shift(-1)}`} className="btn-secondary" aria-label={t("field.prevDay")}>
            ‹
          </Link>
          <h2 className="flex-1 text-center font-medium">{formatDate(day, intl)}</h2>
          <Link href={`/field/my?day=${shift(1)}`} className="btn-secondary" aria-label={t("field.nextDay")}>
            ›
          </Link>
        </div>
        {rows.length === 0 ? (
          <div className="card">
            <EmptyState title={t("field.myEmpty")} />
          </div>
        ) : (
          rows.map((i) => {
            const address = [i.site.address, i.site.city].filter(Boolean).join(", ");
            const nav =
              i.site.latitude && i.site.longitude
                ? `https://www.openstreetmap.org/?mlat=${i.site.latitude}&mlon=${i.site.longitude}#map=17/${i.site.latitude}/${i.site.longitude}`
                : address
                  ? `https://www.openstreetmap.org/search?query=${encodeURIComponent(address)}`
                  : null;
            const phone = i.site.phone || i.site.customer_phone;
            return (
              <article key={i.id} className="card flex flex-col gap-3 p-4">
                <header className="flex items-start gap-2">
                  <div className="flex-1">
                    <p className="text-sm tabular-nums text-muted">
                      {time(i.scheduled_start)}–{time(i.scheduled_end)} · {i.type_label}
                    </p>
                    <Link href={`/field/${i.id}`} className="font-medium text-brand hover:underline">
                      {i.customer_name} — {i.title}
                    </Link>
                  </div>
                  <Badge tone={STATUS_TONE[i.status]}>{t(`field.status.${i.status}`)}</Badge>
                </header>
                <p className="text-sm">{address || i.site.name}</p>
                {i.site.access_notes && <p className="text-sm text-muted">{i.site.access_notes}</p>}
                <div className="flex flex-wrap gap-2">
                  {phone && (
                    <a href={`tel:${phone}`} className="btn-secondary">
                      {t("field.call")}
                    </a>
                  )}
                  {nav && (
                    <a href={nav} target="_blank" rel="noreferrer" className="btn-secondary">
                      {t("field.route")}
                    </a>
                  )}
                </div>
                <ActionPanel i={i} refs={refs} />
              </article>
            );
          })
        )}
      </div>
    </>
  );
}
