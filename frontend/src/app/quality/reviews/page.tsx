import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { reviews, type ReviewRow } from "@/lib/quality";

import { ReviewForm } from "../forms";
import { QualityTabs } from "../tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("quality.tabs.reviews") };
}

/** F09 — management reviews. */
export default async function ReviewsPage() {
  const { t, intl } = await getT();
  let rows: ReviewRow[] = [];
  let entityId = 0;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    rows = (await reviews(entity.id)).data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("quality.title"), href: "/quality" }, { label: t("quality.tabs.reviews") }]} />
      <QualityTabs current="reviews" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("quality.review.new")}>
          <ReviewForm entityId={entityId} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        {rows.length === 0 ? (
          <div className="card h-fit">
            <EmptyState title={t("quality.review.empty")} />
          </div>
        ) : (
          <ul className="card h-fit divide-y divide-line">
            {rows.map((r) => (
              <li key={r.id} className="flex items-center justify-between gap-3 px-4 py-3">
                <div>
                  <Link href={`/quality/reviews/${r.id}`} className="font-medium text-brand hover:underline">
                    {r.title}
                  </Link>
                  <p className="text-sm text-muted">
                    {formatDate(r.held_on, intl)} · {t("quality.review.decisions", { count: r.decisions.length })}
                  </p>
                </div>
                <Badge tone={r.status === "held" ? "success" : "info"}>{t(`quality.review.status.${r.status}`)}</Badge>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
