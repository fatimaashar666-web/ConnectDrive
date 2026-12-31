
"use client";

import { useEffect, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";

import { getCurrentUser } from "@/services/auth-service";

const protectedPrefixes = [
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

const authPages = [
  "/login",
  "/register",
  "/forgot-password",
  "/reset-password",
];

function matchesPath(pathname: string, prefix: string) {
  return pathname === prefix || pathname.startsWith(`${prefix}/`);
}

function isProtectedPath(pathname: string) {
  return protectedPrefixes.some((prefix) =>
    matchesPath(pathname, prefix)
  );
}

function isAuthPage(pathname: string) {
  return authPages.some((page) => matchesPath(pathname, page));
}

export default function SessionHandler() {
  const router = useRouter();
  const pathname = usePathname();

  const checkingRef = useRef(false);

  useEffect(() => {
    let cancelled = false;

    const checkSession = async () => {
      const protectedRoute = isProtectedPath(pathname);
      const authenticationPage = isAuthPage(pathname);

      if (!protectedRoute && !authenticationPage) {
        return;
      }

      if (checkingRef.current) {
        return;
      }

      checkingRef.current = true;

      try {
        const user = await getCurrentUser();

        if (cancelled) return;

        if (!user.is_email_verified && protectedRoute) {
          router.replace("/verify-email");
          return;
        }

        if (authenticationPage) {
          if (user.is_email_verified) {
            router.replace("/dashboard");
          } else {
            router.replace("/verify-email");
          }
        }
      } catch {
        if (cancelled) return;

        if (protectedRoute) {
          const returnPath = encodeURIComponent(pathname);
          router.replace(`/login?from=${returnPath}`);
        }
      } finally {
        checkingRef.current = false;
      }
    };

    void checkSession();

    return () => {
      cancelled = true;
    };
  }, [pathname, router]);

  useEffect(() => {
    const handleSessionExpired = () => {
      if (isProtectedPath(pathname)) {
        router.replace(
          `/login?from=${encodeURIComponent(pathname)}`
        );
      }
    };

    window.addEventListener(
      "session-expired",
      handleSessionExpired
    );

    return () => {
      window.removeEventListener(
        "session-expired",
        handleSessionExpired
      );
    };
  }, [pathname, router]);

  return null;
}
