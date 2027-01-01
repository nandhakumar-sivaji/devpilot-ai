import { NextResponse, type NextRequest } from "next/server";

/**
 * Sends signed-out visitors to the login page before the dashboard loads.
 * This is a convenience only. The API checks the session on every request.
 */
export function proxy(request: NextRequest) {
  if (request.cookies.has("dp_csrf")) return NextResponse.next();
  // The router fetches pages in the background. An empty answer makes it load the page
  // in full when it is opened, and that request is redirected below.
  if (request.headers.get("sec-fetch-dest") === "empty") {
    return new NextResponse(null, { status: 204 });
  }
  const login = new URL("/login", request.url);
  login.searchParams.set("next", request.nextUrl.pathname);
  return NextResponse.redirect(login);
}

export const config = { matcher: ["/dashboard/:path*"] };
