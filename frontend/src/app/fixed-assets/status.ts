import type { Tone } from "@/lib/labels";

export const STATE_TONE: Record<string, Tone> = {
  draft: "neutral",
  in_service: "success",
  disposed: "info",
  scrapped: "neutral",
};
export const COUNT_TONE: Record<string, Tone> = {
  pending: "neutral",
  found: "success",
  damaged: "warning",
  missing: "danger",
};
