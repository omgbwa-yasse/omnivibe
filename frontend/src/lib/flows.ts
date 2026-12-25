/**
 * Main path of each record's lifecycle, shown as the status bar at the top of its page (design.md §6).
 * Side states (cancelled, rejected, suspended…) are not steps: they are added at the end only when
 * the record is in one, so the bar always shows where the record stands.
 */
export const FLOWS = {
  field: ["requested", "scheduled", "travelling", "on_site", "done", "closed"],
  delivery: ["pending", "planned", "out", "delivered"],
  round: ["planned", "in_progress", "completed"],
  ticket: ["new", "assigned", "in_progress", "resolved", "closed"],
  employee: ["draft", "probation", "active", "left"],
  audit: ["planned", "fieldwork", "reporting", "issued", "closed"],
  matter: ["requested", "open", "closed"],
  workOrder: ["draft", "planned", "in_progress", "done", "validated"],
  incident: ["reported", "investigating", "actions", "closed"],
  payPeriod: ["open", "calculated", "validated", "closed"],
  breach: ["open", "assessed", "closed"],
  processing: ["draft", "active", "retired"],
  privacyRequest: ["received", "in_progress", "answered", "closed"],
  nonConformity: ["declared", "analysis", "in_treatment", "to_verify", "closed"],
  review: ["draft", "held"],
  opening: ["draft", "published", "filled"],
  budget: ["draft", "submitted", "voted", "closed"],
  payment: ["pending", "confirmed"],
  paymentBatch: ["draft", "confirmed"],
  fixedAsset: ["draft", "in_service", "disposed"],
  inventory: ["open", "closed"],
  collectionCase: ["active", "promised", "closed"],
  event: ["tentative", "confirmed"],
} as const satisfies Record<string, readonly string[]>;

/** Steps to display: the main path, plus the current state at the end when it is a side state. */
export function flowSteps(flow: keyof typeof FLOWS, current: string, label: (value: string) => string) {
  const values: readonly string[] = FLOWS[flow];
  const all = values.includes(current) ? values : [...values, current];
  return all.map((value) => ({ value, label: label(value) }));
}
