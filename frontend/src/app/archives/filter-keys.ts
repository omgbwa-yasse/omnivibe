/** Filters of the archives home (shared by the server page and the client filter bar). */
export type FilterValues = {
  plan?: string;
  producer?: string;
  recent?: string;
  type?: string;
  status?: string;
  confidential?: string;
};

export const FILTER_KEYS = ["plan", "producer", "recent", "type", "status", "confidential"] as const;
