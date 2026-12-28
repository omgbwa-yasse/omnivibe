"use server";

import { refresh } from "next/cache";
import { cookies } from "next/headers";

import { ASSOCIATION_COOKIE, listAssociations } from "@/lib/association-context";
import { ENTITY_COOKIE, currentEntity } from "@/lib/entity";

export async function selectEntity(form: FormData) {
  const id = Number(form.get("entity"));
  if (!Number.isInteger(id) || id <= 0) return;
  const jar = await cookies();
  jar.set(ENTITY_COOKIE, String(id), {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 365,
  });
  jar.delete(ASSOCIATION_COOKIE);
  refresh();
}

export async function selectAssociation(form: FormData) {
  const value = String(form.get("association") ?? "");
  const jar = await cookies();
  if (value === "all") {
    jar.delete(ASSOCIATION_COOKIE);
    refresh();
    return;
  }

  const id = Number(value);
  if (!Number.isInteger(id) || id <= 0) throw new Error("Invalid association selection.");
  const entity = await currentEntity();
  if (!entity) throw new Error("No current entity.");
  const associations = await listAssociations(entity.id);
  if (!associations.some((association) => association.id === id)) {
    throw new Error("The selected association is not available in the current entity.");
  }
  jar.set(ASSOCIATION_COOKIE, String(id), {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 365,
  });
  refresh();
}
