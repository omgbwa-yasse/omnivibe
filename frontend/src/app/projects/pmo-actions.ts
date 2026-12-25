"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Server actions of the PMO add-ons (projects_raid, projects_portfolio, projects_intake). */
async function run(call: () => Promise<unknown>, ok = "Enregistré."): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok };
}
const id = (form: FormData, k = "id") => encodeURIComponent(String(form.get(k) ?? ""));

export async function saveRisk(_p: FormState, form: FormData): Promise<FormState> {
  const data = formObject(form, [
    "kind",
    "title",
    "description",
    "probability",
    "impact",
    "owner_id",
    "response",
    "due_date",
    "status",
  ]);
  return run(() =>
    form.get("id")
      ? request("PATCH", `/projects_raid/items/${id(form)}`, data)
      : request("POST", `/projects_raid/projects/${id(form, "project")}/items`, data),
  );
}

export async function deleteRisk(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", `/projects_raid/items/${id(form)}`), "Supprimé.");
}

export async function savePortfolio(_p: FormState, form: FormData): Promise<FormState> {
  const data = {
    ...formObject(form, ["kind", "name", "objective"]),
    project_ids: form.getAll("project_ids").map(String),
  };
  return run(() =>
    form.get("id")
      ? request("PATCH", `/projects_portfolio/portfolios/${id(form)}`, data)
      : request("POST", `/projects_portfolio/portfolios?entity=${id(form, "entity")}`, data),
  );
}

export async function submitRequest(_p: FormState, form: FormData): Promise<FormState> {
  const data = formObject(form, ["title", "need", "estimated_budget", "wished_start", "wished_end"]);
  return run(() => request("POST", `/projects_intake/requests?entity=${id(form, "entity")}`, data), "Demande envoyée.");
}

export async function scoreRequest(_p: FormState, form: FormData): Promise<FormState> {
  const data = formObject(form, ["value", "urgency", "alignment", "risk"]);
  return run(() => request("PATCH", `/projects_intake/requests/${id(form)}`, data), "Notes enregistrées.");
}

export async function decideRequest(_p: FormState, form: FormData): Promise<FormState> {
  const action = form.get("decision") === "approve" ? "approve" : "reject";
  return run(
    () => request("POST", `/projects_intake/requests/${id(form)}/${action}`, { note: String(form.get("note") ?? "") }),
    action === "approve" ? "Demande approuvée : le projet est créé en brouillon." : "Demande refusée.",
  );
}
