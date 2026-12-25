"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 37 — server actions; Django checks rights (RG01, RG03) and rules. */
const str = (f: FormData, k: string) => String(f.get(k) ?? "");
const num = (f: FormData, k: string) => (str(f, k).trim() === "" ? null : str(f, k).trim());

/** A01 — new dashboard, then open it. */
export async function createDashboard(_prev: FormState, form: FormData): Promise<FormState> {
  let id: string;
  try {
    id = (
      await request<{ id: string }>("POST", "/dashboards/boards", {
        entity_id: str(form, "entity_id"),
        name: str(form, "name"),
      })
    ).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/dashboards/${id}`);
}

/** A02 — add a widget. */
export async function addWidget(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(str(form, "id"));
  try {
    await request("POST", `/dashboards/boards/${id}/widgets`, {
      indicator: str(form, "indicator"),
      shape: str(form, "shape"),
      period: str(form, "period"),
      width: Number(str(form, "width") || 1),
      title: str(form, "title"),
      target: num(form, "target"),
      warn_at: num(form, "warn_at"),
      alert_at: num(form, "alert_at"),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("dashboards.done") };
}

/** Remove a widget. */
export async function removeWidget(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("DELETE", `/dashboards/widgets/${encodeURIComponent(str(form, "id"))}`);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return {};
}

/** A06, A11, A12, rename, personal default — the `action` field names the endpoint. */
export async function dashboardAction(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(str(form, "id"));
  const action = str(form, "action");
  const { t } = await getT();
  let target: string | null = null;
  try {
    if (action === "rename") await request("PATCH", `/dashboards/boards/${id}`, { name: str(form, "name") });
    else if (action === "share")
      await request("POST", `/dashboards/boards/${id}/share`, {
        visibility: str(form, "visibility"),
        unit_id: num(form, "unit_id"),
        is_entity_default: form.get("is_entity_default") === "on",
      });
    else if (action === "schedule")
      await request("POST", `/dashboards/boards/${id}/schedule`, {
        report_frequency: str(form, "report_frequency"),
        report_recipients: str(form, "report_recipients"),
      });
    else if (action === "copy")
      target = (await request<{ id: string }>("POST", `/dashboards/boards/${id}/copy`, {})).id;
    else if (action === "delete") {
      await request("DELETE", `/dashboards/boards/${id}`);
      target = "";
    } else if (["archive", "restore", "set-default"].includes(action))
      await request("POST", `/dashboards/boards/${id}/${action}`, {});
    else return { error: t("errors.generic") };
  } catch (err) {
    return toFormState(err);
  }
  if (target !== null) redirect(target ? `/dashboards/${target}` : "/dashboards?list=1");
  refresh();
  return { ok: t("dashboards.done") };
}

/** A07 — threshold alert. */
export async function createAlert(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", "/dashboards/alerts", {
      entity_id: str(form, "entity_id"),
      indicator: str(form, "indicator"),
      operator: str(form, "operator"),
      threshold: str(form, "threshold"),
      period: str(form, "period"),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("dashboards.done") };
}

/** Pause, resume or delete an alert. */
export async function alertAction(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(str(form, "id"));
  const action = str(form, "action");
  try {
    if (action === "delete") await request("DELETE", `/dashboards/alerts/${id}`);
    else await request("PATCH", `/dashboards/alerts/${id}`, { is_active: action === "resume" });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return {};
}

/** F04 — new order of the widgets (drag and drop). */
export async function reorderWidgets(boardId: string, ids: string[]): Promise<FormState> {
  try {
    await request("POST", `/dashboards/boards/${encodeURIComponent(boardId)}/reorder`, { ids });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return {};
}
