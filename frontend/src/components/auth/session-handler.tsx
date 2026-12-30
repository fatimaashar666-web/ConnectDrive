"use client";

import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";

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

function isProtectedPath(pathname: string) {
  return protectedPrefixes.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`),
  );
}

export default function SessionHandlerFunction() {
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    const handleSessionExpired = () => {
      if (isProtectedPath(pathname)) {
        router.replace(`/login?from=${encodeURIComponent(pathname)}`);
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
