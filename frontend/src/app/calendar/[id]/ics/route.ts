import { API_URL } from "@/lib/api";
import { relayIcs } from "@/lib/ics-relay";

/** F11 — .ics of one event. */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayIcs(`${API_URL}/calendar/events/${encodeURIComponent(id)}/ics`);
}
