"use client";

import { X } from "lucide-react";
import { useActionState, useState } from "react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { DashboardRow, IndicatorRow, Period, Shape } from "@/lib/dashboards";

import { addWidget, dashboardAction, removeWidget } from "../actions";

const PERIODS: Period[] = ["today", "7d", "30d", "month", "quarter", "year"];

export function RemoveWidget({ id, label }: { id: string; label: string }) {
  const { t } = useT();
  const [, action, pending] = useActionState<FormState, FormData>(removeWidget, {});
  return (
    <form
      action={action}
      onSubmit={(e) => {
        if (!window.confirm(t("dashboards.removeWidgetConfirm", { name: label }))) e.preventDefault();
      }}
    >
      <input type="hidden" name="id" value={id} />
      <button
        type="submit"
        disabled={pending}
        className="grid size-8 place-items-center rounded text-muted hover:bg-brand-subtle hover:text-fg"
        aria-label={t("dashboards.removeWidget", { name: label })}
      >
        <X className="size-4" aria-hidden />
      </button>
    </form>
  );
}

/** A02 — the shapes offered follow the chosen indicator (RG02). */
export function AddWidgetForm({ id, catalogue }: { id: string; catalogue: IndicatorRow[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(addWidget, {});
  const [code, setCode] = useState(catalogue[0]?.code ?? "");
  const shapes: Shape[] = catalogue.find((i) => i.code === code)?.shapes ?? ["kpi"];
  const err = (f: string) => fieldError(state, f);
  if (catalogue.length === 0) return <p className="text-sm text-muted">{t("dashboards.noIndicator")}</p>;
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="id" value={id} />
      <Select
        name="indicator"
        label={t("dashboards.form.indicator")}
        value={code}
        onChange={(e) => setCode(e.target.value)}
        options={catalogue.map((i) => ({ value: i.code, label: `${i.label} (${i.module})` }))}
        error={err("indicator")}
      />
      <div className="grid grid-cols-2 gap-3">
        <Select
          key={code}
          name="shape"
          label={t("dashboards.form.shape")}
          options={shapes.map((s) => ({ value: s, label: t(`dashboards.shape.${s}`) }))}
          error={err("shape")}
        />
        <Select
          name="period"
          label={t("dashboards.form.period")}
          defaultValue="30d"
          options={PERIODS.map((p) => ({ value: p, label: t(`dashboards.period.${p}`) }))}
        />
      </div>
      <Field name="title" label={t("dashboards.form.title")} hint={t("dashboards.form.titleHint")} />
      <Select
        name="width"
        label={t("dashboards.form.width")}
        options={[1, 2, 3, 4].map((w) => ({ value: w, label: t("dashboards.form.columns", { count: w }) }))}
      />
      <div className="grid grid-cols-3 gap-2">
        <Field name="target" type="number" step="any" label={t("dashboards.form.target")} error={err("target")} />
        <Field name="warn_at" type="number" step="any" label={t("dashboards.form.warn")} error={err("warn_at")} />
        <Field name="alert_at" type="number" step="any" label={t("dashboards.form.alert")} error={err("alert_at")} />
      </div>
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        {t("dashboards.actions.addWidget")}
      </button>
    </ActionForm>
  );
}

/** Rename, share (A06), copy (A11), archive / restore / delete (A12), personal default (F06). */
export function BoardActions({ board, units }: { board: DashboardRow; units: { value: number; label: string }[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(dashboardAction, {});
  const [visibility, setVisibility] = useState<string>(board.visibility);
  const can = (a: string) => board.allowed_actions.includes(a as never);
  const section = "flex flex-col gap-3 border-t border-line pt-4 first:border-0 first:pt-0";
  const button = (act: string, primary = false) => (
    <button
      key={act}
      type="submit"
      name="action"
      value={act}
      className={`${primary ? "btn-primary" : "btn-secondary"} justify-center ${act === "delete" ? "text-danger" : ""}`}
      disabled={pending}
    >
      {t(`dashboards.actions.${act}`)}
    </button>
  );
  return (
    <div className="flex flex-col gap-4">
      <FormAlert state={state} />
      {can("edit") && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <input type="hidden" name="id" value={board.id} />
          <input type="hidden" name="action" value="rename" />
          <Field
            id="board-name"
            name="name"
            required
            defaultValue={board.name}
            label={t("dashboards.form.name")}
            error={fieldError(state, "name")}
          />
          <button type="submit" className="btn-secondary justify-center" disabled={pending}>
            {t("dashboards.actions.rename")}
          </button>
        </ActionForm>
      )}
      {can("share") && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <input type="hidden" name="id" value={board.id} />
          <input type="hidden" name="action" value="share" />
          <Select
            name="visibility"
            label={t("dashboards.form.visibility")}
            value={visibility}
            onChange={(e) => setVisibility(e.target.value)}
            options={(["private", "unit", "entity"] as const).map((v) => ({
              value: v,
              label: t(`dashboards.visibility.${v}`),
            }))}
          />
          {visibility === "unit" && (
            <Select
              name="unit_id"
              label={t("dashboards.form.unit")}
              placeholder="—"
              defaultValue={board.unit_id ?? ""}
              options={units}
              error={fieldError(state, "unit_id")}
            />
          )}
          {visibility === "entity" && (
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" name="is_entity_default" defaultChecked={board.is_entity_default} />
              {t("dashboards.form.entityDefault")}
            </label>
          )}
          <button type="submit" className="btn-secondary justify-center" disabled={pending}>
            {t("dashboards.actions.share")}
          </button>
        </ActionForm>
      )}
      {can("edit") && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <input type="hidden" name="id" value={board.id} />
          <input type="hidden" name="action" value="schedule" />
          <Select
            name="report_frequency"
            label={t("dashboards.report.frequency")}
            defaultValue={board.report_frequency}
            options={(["", "weekly", "monthly"] as const).map((v) => ({
              value: v,
              label: t(`dashboards.report.${v || "none"}`),
            }))}
          />
          <Field
            id="board-recipients"
            name="report_recipients"
            defaultValue={board.report_recipients}
            label={t("dashboards.report.recipients")}
            placeholder="dg@exemple.cm, daf@exemple.cm"
            error={fieldError(state, "report_recipients")}
          />
          {board.report_last_sent && (
            <p className="text-xs text-muted">
              {t("dashboards.report.lastSent", { date: new Date(board.report_last_sent).toLocaleDateString() })}
            </p>
          )}
          <div className="flex gap-2">
            <button type="submit" className="btn-secondary flex-1 justify-center" disabled={pending}>
              {t("dashboards.report.save")}
            </button>
            <a
              href={`/dashboards/${board.id}/pdf`}
              target="_blank"
              rel="noopener"
              className="btn-secondary justify-center"
            >
              PDF
            </a>
          </div>
        </ActionForm>
      )}
      <ActionForm
        action={action}
        state={state}
        className={section}
        noValidate
        onSubmitCapture={(e) => {
          const act = ((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null)?.value;
          if (act === "delete" && !window.confirm(t("dashboards.deleteConfirm", { name: board.name })))
            e.preventDefault();
        }}
      >
        <input type="hidden" name="id" value={board.id} />
        {!board.archived_at && button("set-default")}
        {(["copy", "archive", "restore", "delete"] as const).filter(can).map((a) => button(a))}
      </ActionForm>
    </div>
  );
}
