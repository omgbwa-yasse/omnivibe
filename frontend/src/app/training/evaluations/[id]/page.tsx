import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { formatDate } from "@/lib/labels";
import { evaluation } from "@/lib/training";

import { submitEvaluation } from "../../actions";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("training.evaluation") };
}

/** F17 / F18 — answer a hot (participant) or cold (manager) evaluation. */
export default async function EvaluationPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let ev;
  try {
    ev = await evaluation(id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const scores = [1, 2, 3, 4, 5].map((n) => ({ value: n, label: String(n) }));
  return (
    <>
      <ControlPanel crumbs={[{ label: t("training.title"), href: "/training" }, { label: t("training.evaluation") }]} />
      <div className="mx-auto max-w-[800px] p-4">
        <section className="card p-4">
          <h1 className="text-lg font-semibold">
            {t(`training.evalKinds.${ev.kind}`)} — {ev.course}
          </h1>
          <p className="mb-3 text-sm text-muted">
            {ev.employee} · {formatDate(ev.due_on, intl)}
          </p>
          {ev.submitted_at ? (
            <p className="text-sm">
              {t("training.answered")} {ev.average ? `(${ev.average} / 5)` : ""}
            </p>
          ) : (
            <SubmitForm action={submitEvaluation} label={t("training.send")} className="flex flex-col gap-3">
              <input type="hidden" name="id" value={ev.id} />
              <p className="text-sm text-muted">{t("training.scoreHint")}</p>
              {ev.questions.map((q) =>
                q.kind === "score" ? (
                  <Select key={q.code} name={`q_${q.code}`} label={q.text} required placeholder="" options={scores} />
                ) : (
                  <Field key={q.code} name={`q_${q.code}`} label={q.text} className="w-full" />
                ),
              )}
            </SubmitForm>
          )}
        </section>
      </div>
    </>
  );
}
