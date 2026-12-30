import { type NextRequest } from "next/server";

import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

import { FLASH } from "../flash";

/** The network sends the browser back here after the login, with a one-time code. */
export async function GET(req: NextRequest) {
  const en = (await getT()).locale === "en";
  const q = req.nextUrl.searchParams;
  let message: string;
  if (q.get("error") || !q.get("code")) {
    message = en ? "!The connection was cancelled." : "!La connexion a été annulée.";
  } else {
    try {
      const out = await request<{ names: string[] }>("POST", "/marketing_social_publish/accounts/finish", {
        code: q.get("code"),
        state: q.get("state"),
      });
      message = `${en ? "Connected:" : "Connecté :"} ${out.names.join(", ")}`;
    } catch (err) {
      const state = await toFormState(err);
      const reason = Object.values(state.fields ?? {}).flat()[0] ?? state.error;
      message = `!${reason || (en ? "The connection failed." : "La connexion a échoué.")}`;
    }
  }
  // Relative address: behind a proxy, the address of the request is not the public one.
  return new Response(null, {
    status: 303,
    headers: {
      Location: "/marketing/social/accounts",
      "Set-Cookie": `${FLASH}=${encodeURIComponent(message.slice(0, 500))}; Path=/marketing/social/accounts; Max-Age=15; HttpOnly; SameSite=Lax`,
      "Cache-Control": "no-store",
    },
  });
}
