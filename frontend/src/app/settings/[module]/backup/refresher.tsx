"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/** Reloads the page every 2 s while a backup or import runs in the background. */
export function Refresher({ active }: { active: boolean }) {
  const router = useRouter();
  useEffect(() => {
    if (!active) return;
    const id = setInterval(() => router.refresh(), 2000);
    return () => clearInterval(id);
  }, [active, router]);
  return null;
}
