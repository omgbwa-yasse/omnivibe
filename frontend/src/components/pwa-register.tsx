"use client";

import { useEffect } from "react";

/** Registers the app shell worker (public/sw.js), in production only: in development the built files change
 *  without a new name and a kept copy would hide the change. */
export function PwaRegister() {
  useEffect(() => {
    if (process.env.NODE_ENV !== "production" || !("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
  }, []);
  return null;
}
