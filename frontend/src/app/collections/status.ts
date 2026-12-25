import type { Tone } from "@/lib/labels";

export const CASE_TONE: Record<string, Tone> = {
  active: "warning",
  promised: "info",
  disputed: "brand",
  legal: "danger",
  closed: "neutral",
};
export const PROMISE_TONE: Record<string, Tone> = {
  open: "info",
  kept: "success",
  broken: "danger",
  cancelled: "neutral",
};
