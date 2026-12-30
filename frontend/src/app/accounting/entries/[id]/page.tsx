import type { Metadata } from "next";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { entry as getEntry, type EntryRow } from "@/lib/finance";

import { deleteDraft, entryAction } from "../../actions";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("accounting.entry") };
}

/** F03 / F04 — an entry: lines, post (draft), reverse (posted), delete (draft). */
export default async function EntryPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let e: EntryRow;
  try {
    e = await getEntry(id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (p: string) => (e.can ?? []).includes(`accounting.${p}`);
  const fmt = new Intl.NumberFormat(intl, { minimumFractionDigits: 0, maximumFractionDigits: 4 });
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("accounting.title"), href: "/accounting" },
          { label: e.number || t("accounting.states.draft") },
        ]}
      >
        <Badge tone={e.state === "posted" ? "success" : "warning"}>{t(`accounting.states.${e.state}`)}</Badge>
      </ControlPanel>
      <div className="flex flex-col gap-4 p-4">
        <dl className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
          {(
            [
              ["accounting.date", e.date],
              ["accounting.journal", e.journal],
              ["accounting.label", e.label],
              ["accounting.reference", e.reference || "—"],
              ["accounting.currency", `${e.currency} (${e.rate})`],
              ["accounting.source", e.source || "—"],
            ] as const
          ).map(([k, v]) => (
            <div key={k}>
              <dt className="text-muted">{t(k)}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
        <table className="w-full rounded border border-line bg-surface text-sm">
          <thead className="text-muted">
            <tr>
              <th className="p-2 text-start">{t("accounting.account")}</th>
              <th className="p-2 text-start">{t("accounting.partner")}</th>
              <th className="p-2 text-start">{t("accounting.label")}</th>
              <th className="p-2 text-end">{t("accounting.debit")}</th>
              <th className="p-2 text-end">{t("accounting.credit")}</th>
              <th className="p-2 text-start">{t("accounting.matching")}</th>
            </tr>
          </thead>
          <tbody>
            {(e.lines ?? []).map((l) => (
              <tr key={l.id} className="border-t border-line">
                <td className="p-2">
                  {l.account} <span className="text-muted">{l.account_name}</span>
                </td>
                <td className="p-2">{l.partner_name}</td>
                <td className="p-2">{l.label}</td>
                <td className="p-2 text-end tabular-nums">{Number(l.debit) ? fmt.format(Number(l.debit)) : ""}</td>
                <td className="p-2 text-end tabular-nums">{Number(l.credit) ? fmt.format(Number(l.credit)) : ""}</td>
                <td className="p-2">{l.matching}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="flex flex-wrap gap-4">
          {e.state === "draft" && can("post_entries") && (
            <SubmitForm action={entryAction} label={t("accounting.post")} inline>
              <input type="hidden" name="id" value={e.id} />
              <input type="hidden" name="action" value="post" />
            </SubmitForm>
          )}
          {e.state === "draft" && can("enter_entries") && (
            <SubmitForm action={deleteDraft} label={t("accounting.deleteDraft")} tone="secondary" inline>
              <input type="hidden" name="id" value={e.id} />
            </SubmitForm>
          )}
          {e.state === "posted" && !e.reversed && !e.reversal_of && can("post_entries") && (
            <SubmitForm action={entryAction} label={t("accounting.reverse")} tone="secondary">
              <input type="hidden" name="id" value={e.id} />
              <input type="hidden" name="action" value="reverse" />
              <Field name="date" type="date" label={t("accounting.reversalDate")} />
            </SubmitForm>
          )}
        </div>
      </div>
    </>
  );
}
