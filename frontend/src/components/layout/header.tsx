"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, ArrowUpRight, ChevronDown, LogOut, UserRound } from "lucide-react";
import Logo from "../home/logo";
import { getCurrentUser, logoutUser } from "@/services/auth-service";
import type { UserResponse } from "@/types/user";

const navigation = [
  { label: "Features", href: "/features" },
  { label: "Channels", href: "/channels" },
  { label: "How it works", href: "/how-it-works" },
  { label: "Pricing", href: "/pricing" },
];

export default function Header() {
  const [currentUser, setCurrentUser] = useState<UserResponse | null>(null);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [logoutError, setLogoutError] = useState<string | null>(null);
  const menuRef = useRef<HTMLDetailsElement>(null);
  const router = useRouter();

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
    } finally {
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
    <header className="sticky top-0 z-50 border-b border-violet-800 bg-violet-700 text-white backdrop-blur-xl">
      <nav className="mx-auto flex h-[76px] max-w-7xl items-center justify-between px-5 lg:px-8">
        <Logo variant="inverse" />

        <div className="hidden items-center gap-8 lg:flex">
          {navigation.map((item) => (
            <Link
              key={item.label}
              href={item.href}
              className="text-sm font-medium text-violet-100 transition hover:text-white"
            >
              {item.label}
            </Link>
          ))}
        </div>

        <div className="flex shrink-0 items-center gap-2 sm:gap-3">
          {!currentUser && (
            <Link
              href="/login"
              className="hidden text-sm font-semibold text-violet-100 transition hover:text-white sm:inline-flex"
            >
              Log in
            </Link>
          )}
          <Link
            href="/contact"
            className="hidden h-10 items-center gap-2 rounded-lg bg-black px-4 text-sm font-semibold text-white shadow-lg shadow-black/20 transition hover:-translate-y-0.5 hover:bg-slate-800 lg:inline-flex"
          >
            Talk to Sales
            <ArrowRight size={15} />
          </Link>
          {!currentUser ? (
            <Link
              href="/register"
              className="inline-flex h-10 shrink-0 items-center gap-2 rounded-lg bg-blue-600 px-3 text-sm font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:-translate-y-0.5 hover:bg-blue-700 sm:px-4"
            >
              Get started
              <ArrowUpRight size={15} />
            </Link>
          ) : (
            <details ref={menuRef} className="group relative">
              <summary className="flex h-10 cursor-pointer list-none items-center gap-2 rounded-lg px-2 text-white transition hover:bg-violet-600 focus-visible:outline-2 focus-visible:outline-white sm:px-3 [&::-webkit-details-marker]:hidden">
                <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-blue-400 text-xs font-bold text-blue-800 dark:bg-blue-700/80 dark:text-blue-200">
                  {userInitials || <UserRound size={16} aria-hidden="true" />}
                </span>
                <span className="hidden max-w-36 truncate text-sm font-semibold sm:inline">{userName}</span>
                <ChevronDown size={16} className="hidden sm:block" aria-hidden="true" />
                <span className="sr-only">Open account menu</span>
              </summary>
              <div className="absolute right-0 z-50 mt-2 w-60 rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl dark:border-slate-700 dark:bg-slate-900">
                <div className="border-b border-slate-100 px-3 py-2.5 dark:border-slate-800">
                  <p className="truncate text-sm font-semibold text-slate-900 dark:text-white">{userName}</p>
                  <p className="truncate text-xs text-slate-500 dark:text-slate-400">{currentUser.email}</p>
                </div>
                <Link href="/dashboard" className="block rounded-lg px-3 py-2 text-sm text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800">Dashboard</Link>
                <Link href="/profile" className="block rounded-lg px-3 py-2 text-sm text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800">Profile</Link>
                <Link href="/organization" className="block rounded-lg px-3 py-2 text-sm text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800">Organization</Link>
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
          )}
        </div>
      </nav>
    </header>
  );
}
