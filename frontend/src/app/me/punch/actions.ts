"use server";

import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

export type PunchResult = { ok?: string; error?: string; result?: string };

const WHY: Record<string, string> = {
  imprecise: "Position trop imprécise : réessayez à l'extérieur ou activez le GPS précis.",
  outside: "Vous êtes hors de la zone de pointage",
};

/** Add-on attendance_geofence: own punch from the phone's position. */
export async function geoPunch(position: {
  latitude: number;
  longitude: number;
  accuracy_m: number;
}): Promise<PunchResult> {
  try {
    const r = await request<{ result: string; zone: string | null; distance_m: number }>(
      "POST",
      "/attendance_geofence/punch",
      position,
    );
    if (r.result === "accepted") return { ok: `Pointage enregistré (${r.zone}).`, result: r.result };
    return {
      error: r.result === "outside" ? `${WHY.outside} « ${r.zone} » (à ${r.distance_m} m).` : WHY.imprecise,
      result: r.result,
    };
  } catch (err) {
    const s = await toFormState(err);
    return { error: s.error ?? "Pointage impossible." };
  }
}
