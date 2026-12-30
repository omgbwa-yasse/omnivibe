import { NextResponse, type NextRequest } from "next/server";

/**
 * Sends signed-out visitors to /login. This is only a convenience: Django checks the token
 * on every API call, so a forged cookie gets nothing (pages then redirect on 401).
 */
export function proxy(request: NextRequest) {
  if (request.cookies.has("omni_token")) return NextResponse.next();
  const url = request.nextUrl.clone();
  url.pathname = "/login";
  url.search =
    request.nextUrl.pathname === "/"
      ? ""
      : `?next=${encodeURIComponent(request.nextUrl.pathname + request.nextUrl.search)}`;
  return NextResponse.redirect(url);
}

export const config = {
  // Everything except the login page, Next internals and static files.
  matcher: [
    "/((?!login|s/|f/|portal/|portail|customer-portal|espace-client|booking|reserver|careers|carrieres|payer|signer|aide/|partage/|office/s/|_next/|settings/[^/]+/backup/upload|favicon\\.ico|manifest\\.webmanifest|sw\\.js|.*\\.(?:png|svg|ico|jpg|webp)$).*)",
  ],
};
