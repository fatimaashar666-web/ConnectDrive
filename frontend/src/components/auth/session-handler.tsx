"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function SessionHandlerFunction() {
  const router = useRouter();

  useEffect(() => {
    const handleSessionExpired = () => {
      router.replace("/login");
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
  }, [router]);

  return null;
}
