import type { Metadata } from "next";

import { ControlPanel } from "@/components/ui";

import { PunchButton } from "./punch-button";

export const metadata: Metadata = { title: "Pointer" };

/** Add-on attendance_geofence: punch in / out from the phone, inside an authorised zone. */
export default function PunchPage() {
  return (
    <>
      <ControlPanel crumbs={[{ label: "Mon espace", href: "/me" }, { label: "Pointer" }]} />
      <div className="mx-auto flex max-w-md flex-col items-center gap-4 p-8 text-center">
        <h1 className="text-xl font-medium">Pointage géolocalisé</h1>
        <p className="text-sm text-muted">
          Votre position est envoyée une seule fois, au moment du pointage, pour vérifier que vous êtes sur un lieu de
          travail autorisé.
        </p>
        <PunchButton />
      </div>
    </>
  );
}
