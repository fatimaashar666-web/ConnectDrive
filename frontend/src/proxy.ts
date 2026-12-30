import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

// Keep the public marketing site open. Add new private route roots here.
const PROTECTED_PREFIXES = [
  "/dashboard",
  "/apps",
  "/campaigns",
  "/contacts",
  "/event-definitions",
  "/events",
  "/in-app",
  "/organization",
  "/profile",
  "/push",
  "/sdk",
  "/segments",
  "/tags",
  "/templates",
  "/webhooks",
];

const AUTH_PAGES = [
  "/login",
  "/register",
  "/forgot-password",
  "/reset-password",
];

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL;

function matchesPath(pathname: string, prefix: string) {
  return pathname === prefix || pathname.startsWith(`${prefix}/`);
}

function isProtectedPath(pathname: string) {
  return PROTECTED_PREFIXES.some((prefix) => matchesPath(pathname, prefix));
}

/* function redirectToLogin(request: NextRequest) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set(
    "from",
    `${request.nextUrl.pathname}${request.nextUrl.search}`
    );
    return NextResponse.redirect(loginUrl);
  }*/

function getSafeReturnPath(request: NextRequest) {
  const requestedPath = request.nextUrl.searchParams.get("from");
  if (
    requestedPath &&
    requestedPath.startsWith("/") &&
    !requestedPath.startsWith("//") &&
    isProtectedPath(requestedPath.split("?")[0])
  ) {
    return requestedPath;
  }

  return "/dashboard";
}

export async function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Always serve the public home page without checking cookies or the API.
  if (pathname === "/") {
    return NextResponse.next();
  }

  const isProtected = isProtectedPath(pathname);
  const isAuthPage = AUTH_PAGES.some((page) => matchesPath(pathname, page));

  // The homepage and all other public pages remain accessible without login.
  if (!isProtected && !isAuthPage) {
    return NextResponse.next();
  }

  // Verification is a public step so users can complete it after signing up.
  if (matchesPath(pathname, "/verify-email")) {
    return NextResponse.next();
  }

  const accessToken = request.cookies.get("access_token")?.value;
  //if (!accessToken) {
  //  return isProtected ? redirectToLogin(request) : NextResponse.next();
  //}

  if (!API_BASE_URL) {
    if (isProtected) {
      return NextResponse.json(
        { detail: "API configuration is missing." },
        { status: 500 }
      );
    }

    return NextResponse.next();
  }

  try {
    // FastAPI exposes the authenticated profile at /users/profile.
    const response = await fetch(
      `${API_BASE_URL.replace(/\/$/, "")}/users/profile`,
      {
        method: "GET",
        headers: {
          Cookie: request.headers.get("cookie") ?? "",
        },
        cache: "no-store",
      }
    );

    //if (response.status === 401 || response.status === 403) {
    //  return isProtected ? redirectToLogin(request) : NextResponse.next();
    //}

    if (!response.ok) {
      if (isProtected) {
        return NextResponse.json(
          { detail: "Unable to validate your session." },
          { status: 503 }
        );
      }

      return NextResponse.next();
    }

    const user = await response.json();

    if (!user.is_email_verified && isProtected) {
      const verifyUrl = new URL("/verify-email", request.url);
      verifyUrl.searchParams.set(
        "from",
        `${request.nextUrl.pathname}${request.nextUrl.search}`
      );
      return NextResponse.redirect(verifyUrl);
    }

    // A signed-in user should continue to their requested private page.
    if (user.is_email_verified && isAuthPage) {
      return NextResponse.redirect(
        new URL(getSafeReturnPath(request), request.url)
      );
    }

    return NextResponse.next();
  } catch (error) {
    console.error("Authentication proxy error:", error);

    return isProtected
      ? NextResponse.json(
          { detail: "Authentication service is unavailable." },
          { status: 503 }
        )
      : NextResponse.next();
  }
}

export const config = {
  matcher: [
    "/((?!api|_next/static|_next/image|favicon.ico|.*\\..*).*)",
  ],
};
