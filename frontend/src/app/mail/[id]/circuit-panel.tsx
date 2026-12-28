"use client";

import Link from "next/link";
import { useActionState } from "react";
import { AlarmClock, CircleCheck, CircleDot, CircleX, Play, Route } from "lucide-react";

import { ActionForm, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { Badge } from "@/components/badge";
import { useT } from "@/i18n/client";
import type { CircuitProgress, CircuitStep } from "@/lib/api";

import { startCircuit } from "../actions";

const fmt = (d: string | null) => (d ? new Date(d).toLocaleDateString("fr-FR") : "—");

function StepIcon({ step }: { step: CircuitStep }) {
  if (step.state === "approved") return <CircleCheck className="size-5 text-success" aria-hidden />;
  if (step.state === "rejected") return <CircleX className="size-5 text-danger" aria-hidden />;
  if (step.state === "pending")
    return step.late ? (
      <AlarmClock className="size-5 text-danger" aria-hidden />
    ) : (
      <CircleDot className="size-5 text-brand" aria-hidden />
    );
  return <CircleDot className="size-5 text-muted opacity-40" aria-hidden />;
}

/**
 * Add-on « Routing workflow »: the circuit followed by the mail, office by office, with each step's
 * deadline and its lateness; or, when it follows none yet, the choice of a mail type to start one.
 */
export function CircuitPanel({
  mailId,
  progress,
  available,
  canStart,
}: {
  mailId: string;
  progress: CircuitProgress | null;
  available: { id: number; name: string }[];
  canStart: boolean;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(startCircuit, {});

  if (!progress) {
    if (!canStart || available.length === 0) return null;
    return (
      <section className="card p-6" aria-labelledby="circuit">
        <h2 id="circuit" className="mb-3 flex items-center gap-2 text-lg font-medium">
          <Route className="size-5" aria-hidden /> {t("mail.circuit.title", { defaultValue: "Circuit de traitement" })}
        </h2>
        <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2" noValidate>
          <FormAlert state={state} />
          <input type="hidden" name="id" value={mailId} />
          <Select
            name="circuit_id"
            label={t("mail.circuit.type", { defaultValue: "Type de courrier (circuit de traitement)" })}
            error={fieldError(state, "circuit_id")}
            options={available.map((c) => ({ value: c.id, label: c.name }))}
          />
          <button type="submit" className="btn-primary" disabled={pending}>
            <Play className="size-4" aria-hidden /> {t("mail.circuit.start", { defaultValue: "Démarrer le circuit" })}
          </button>
        </ActionForm>
      </section>
    );
  }

  const done = progress.status === "approved" || progress.status === "rejected";
  return (
    <section className="card p-6" aria-labelledby="circuit">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <h2 id="circuit" className="flex items-center gap-2 text-lg font-medium">
          <Route className="size-5" aria-hidden /> {progress.circuit.name}
          <span className="font-mono text-sm font-normal text-muted">{progress.instance_number}</span>
        </h2>
        <div className="flex gap-2">
          {progress.late && <Badge tone="danger">{t("mail.circuit.late", { defaultValue: "En retard" })}</Badge>}
          <Badge tone={done ? (progress.status === "approved" ? "success" : "danger") : "info"}>
            {done
              ? progress.status === "approved"
                ? t("mail.circuit.done", { defaultValue: "Abouti" })
                : t("mail.circuit.rejected", { defaultValue: "Rejeté" })
              : progress.current
                ? `${t("mail.circuit.at", { defaultValue: "Chez" })} ${progress.current.office}`
                : t("mail.circuit.running", { defaultValue: "En cours" })}
          </Badge>
        </div>
      </div>
      <ol className="flex flex-col">
        {progress.steps.map((s, i) => (
          <li key={s.key} className="flex gap-3">
            <div className="flex flex-col items-center">
              <StepIcon step={s} />
              {i < progress.steps.length - 1 && <span className="w-px flex-1 bg-line" aria-hidden />}
            </div>
            <div className={`pb-4 ${s.state === "waiting" ? "text-muted" : ""}`}>
              <p className="font-medium">
                {s.name} <span className="font-normal text-muted">· {s.office || "—"}</span>
              </p>
              <p className="text-sm">
                {s.state === "pending" ? (
                  <span className={s.late ? "font-medium text-danger-text" : ""}>
                    {t("mail.circuit.dueOn", { defaultValue: "À traiter avant le" })} {fmt(s.due_on)}
                    {s.late && ` — ${s.days_late} j de retard`}
                  </span>
                ) : s.state === "waiting" ? (
                  `${t("mail.circuit.allowed", { defaultValue: "Délai d'exécution" })} : ${s.due_days} j`
                ) : (
                  <>
                    {s.state === "approved"
                      ? t("mail.circuit.validated", { defaultValue: "Traité" })
                      : t("mail.circuit.rejectedStep", { defaultValue: "Rejeté" })}{" "}
                    {s.decided_by && `par ${s.decided_by}`} {s.decided_at && `le ${fmt(s.decided_at)}`}
                    {s.due_on && s.decided_at && s.decided_at.slice(0, 10) > s.due_on && (
                      <span className="text-danger-text"> (hors délai)</span>
                    )}
                  </>
                )}
              </p>
              {s.comment && <p className="text-sm text-muted">« {s.comment} »</p>}
            </div>
          </li>
        ))}
      </ol>
      <Link href={`/apps/workflows/instances/${progress.instance_id}`} className="text-sm text-brand hover:underline">
        {t("mail.circuit.open", { defaultValue: "Ouvrir la demande dans Workflows" })}
      </Link>
    </section>
  );
}
