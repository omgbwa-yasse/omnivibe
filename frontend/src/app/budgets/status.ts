import type { Tone } from "@/lib/labels";

export const STATUS_TONE: Record<string, Tone> = {
  draft: "neutral",
  submitted: "info",
  voted: "success",
  superseded: "neutral",
  rejected: "danger",
  closed: "neutral",
};
