import type { Tone } from "@/lib/labels";

export const STATUS_TONE: Record<string, Tone> = {
  pending: "warning",
  confirmed: "success",
  failed: "danger",
  cancelled: "neutral",
  refunded: "info",
  voided: "danger",
  draft: "neutral",
};
