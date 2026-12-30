"use client";

import { useEffect, useRef, useState } from "react";
import { ChevronDown, LogOut, Menu, UserRound, X } from "lucide-react";
import Link from "next/link";
import Logo from "@/components/home/logo";
import { getCurrentUser, logoutUser } from "@/services/auth-service";
import { useRouter } from "next/navigation";
import type { UserResponse } from "@/types/user";
type DashboardHeaderProps = { isMenuOpen: boolean; onMenuToggle: () => void };

export default function DashboardHeader({
  isMenuOpen,
  onMenuToggle,
}: DashboardHeaderProps) {
  const router = useRouter();
  const [currentUser, setCurrentUser] = useState<UserResponse | null>(null);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [logoutError, setLogoutError] = useState<string | null>(null);
  const menuRef = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    let isMounted = true;
    getCurrentUser()
      .then((user) => {
        if (isMounted) setCurrentUser(user);
      })
      .catch(() => {
        if (isMounted) setCurrentUser(null);
      });
    return () => {
      isMounted = false;
    };
  }, []);

  async function handleLogout() {
    setIsLoggingOut(true);
    setLogoutError(null);
    try {
      await logoutUser();
      setCurrentUser(null);
      if (menuRef.current) menuRef.current.open = false;
      router.replace("/");
      router.refresh();
    } catch {
      setLogoutError("Unable to log out. Please try again.");
      setIsLoggingOut(false);
    }
  }

  const userName = currentUser?.full_name?.trim() || currentUser?.email || "Account";
  const userInitials = userName
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");

  return (
    <header className="sticky top-0 z-50 flex h-16 items-center justify-between border-b border-violet-800 bg-violet-700 px-4 text-white sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          aria-label={isMenuOpen ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={isMenuOpen}
          onClick={onMenuToggle}
          className="flex size-10 items-center justify-center rounded-lg text-white hover:bg-violet-600 focus-visible:outline-2 focus-visible:outline-white lg:hidden"
        >
          {isMenuOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
        <Logo variant="inverse" />
        <span className="hidden border-l border-violet-500 pl-4 text-sm font-medium text-violet-100 sm:inline">
          Workspace
        </span>
      </div>

      <details ref={menuRef} className="group relative">
        <summary className="flex h-10 cursor-pointer list-none items-center gap-2 rounded-lg px-2 text-white transition hover:bg-violet-600 focus-visible:outline-2 focus-visible:outline-white sm:px-3 [&::-webkit-details-marker]:hidden">
          <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-blue-700 text-xs font-bold text-white">
            {userInitials || <UserRound size={16} aria-hidden="true" />}
          </span>
          <span className="hidden max-w-40 truncate text-sm font-semibold sm:inline">{userName}</span>
          <ChevronDown size={16} className="hidden sm:block" aria-hidden="true" />
          <span className="sr-only">Open account menu</span>
        </summary>
        <div className="absolute right-0 z-50 mt-2 w-60 rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl dark:border-slate-700 dark:bg-slate-900">
          <div className="border-b border-slate-100 px-3 py-2.5 dark:border-slate-800">
            <p className="truncate text-sm font-semibold text-slate-900 dark:text-white">{userName}</p>
            {currentUser?.email && <p className="truncate text-xs text-slate-500 dark:text-slate-400">{currentUser.email}</p>}
          </div>
          <Link href="/profile" className="block rounded-lg px-3 py-2 text-sm text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800">Profile</Link>
          {logoutError && <p role="alert" className="px-3 py-2 text-xs text-red-600">{logoutError}</p>}
          <button
            type="button"
            onClick={handleLogout}
            disabled={isLoggingOut}
            className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-60 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <LogOut size={15} aria-hidden="true" />
            {isLoggingOut ? "Logging out..." : "Log out"}
          </button>
        </div>
      </details>
    </header>
  );
}
