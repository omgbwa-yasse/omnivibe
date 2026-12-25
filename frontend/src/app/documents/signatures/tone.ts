/** Badge colour of a signature request or signer status. */
export function signTone(status: string): "success" | "danger" | "warning" | "neutral" {
  if (status === "signed") return "success";
  if (status === "declined" || status === "cancelled") return "danger";
  if (status === "expired") return "neutral";
  return "warning";
}
