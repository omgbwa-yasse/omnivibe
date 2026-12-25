import { getT } from "@/i18n/server";

/**
 * Shown at once while a page loads its data (Doherty: feedback within 400 ms). The skeleton has the
 * shape of a list page so the screen does not jump when the content arrives.
 */
export default async function Loading() {
  const { t } = await getT();
  return (
    <div className="flex flex-col gap-4 p-4" role="status" aria-busy="true">
      <span className="sr-only">{t("common.loading")}</span>
      <div className="h-8 w-56 animate-pulse rounded-md bg-gray-200 dark:bg-gray-800" />
      <div className="card flex flex-col gap-3 p-4">
        {Array.from({ length: 6 }, (_, i) => (
          <div
            key={i}
            className="h-5 animate-pulse rounded bg-gray-100 dark:bg-gray-800"
            style={{ width: `${90 - i * 7}%` }}
          />
        ))}
      </div>
    </div>
  );
}
