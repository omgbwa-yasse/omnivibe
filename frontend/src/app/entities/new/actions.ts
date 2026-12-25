"use server";

import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { formObject, toFormState } from "@/lib/actions";
import { Entity } from "@/lib/api";

export async function createEntity(_prev: FormState, form: FormData): Promise<FormState> {
  const data = formObject(form, ["name", "organisation_name", "country", "currency", "country_pack"]);
  for (const k of ["country", "currency"]) data[k] = String(data[k] ?? "").toUpperCase();
  let id: number;
  try {
    // `getAttribute` is in outlet-orm's .d.ts but not implemented at runtime: use toJSON().
    id = Number((await Entity.create(data)).toJSON().id);
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/entities/${id}`);
}
