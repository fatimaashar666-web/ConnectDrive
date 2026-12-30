"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { AlertCircle, BadgeCheck, LoaderCircle, Mail } from "lucide-react";
import Logo from "@/components/home/logo";
import { verifyContactIdentityEmail } from "@/services/contact-identities-service";

function VerifyContactEmailContent() {
  const token = useSearchParams().get("token");
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [message, setMessage] = useState("");

  async function verify() {
    if (!token || status === "loading") return;
    setStatus("loading");
    try {
      const result = await verifyContactIdentityEmail(token);
      setMessage(result.message);
      setStatus("success");
    } catch {
      setMessage("This verification link is invalid, expired, or already used.");
      setStatus("error");
    }
  }

  const succeeded = status === "success";
  return (
    <main className="mx-auto w-full max-w-md">
      <div className="mb-8 flex justify-center">
        <Logo />
      </div>

      <section className="rounded-2xl border border-violet-700/20 bg-white p-6 text-center shadow-xl shadow-slate-900/10 dark:border-slate-800 dark:bg-slate-900 sm:p-8">
        <header>
          <div
            className={`mx-auto mb-5 flex size-12 items-center justify-center rounded-2xl ${
              succeeded
                ? "bg-emerald-50 text-emerald-600 dark:bg-emerald-500/10 dark:text-emerald-300"
                : status === "error"
                  ? "bg-red-50 text-red-600 dark:bg-red-500/10 dark:text-red-300"
                  : "bg-violet-50 text-violet-700 dark:bg-violet-500/10 dark:text-violet-300"
            }`}
          >
            {succeeded ? (
              <BadgeCheck size={24} aria-hidden="true" />
            ) : status === "error" ? (
              <AlertCircle size={24} aria-hidden="true" />
            ) : (
              <Mail size={22} aria-hidden="true" />
            )}
          </div>
          <h1 className="text-3xl font-semibold tracking-tight text-slate-950 dark:text-white">
            {status === "loading"
              ? "Verifying contact email"
              : succeeded
                ? "Email verified"
                : "Verify contact email"}
          </h1>
          <p className="mt-2 text-base leading-6 text-slate-600 dark:text-slate-400">
            {status === "idle" && token
              ? "Confirm this email address so it can receive email campaigns."
              : status === "idle"
                ? "This link does not contain a verification token."
                : status === "loading"
                  ? "Please wait while we confirm this email address."
                  : message}
          </p>
        </header>

        {status === "error" && (
          <div
            role="alert"
            className="mt-5 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-3 text-left text-sm text-red-800 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-300"
          >
            <AlertCircle size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
            <span>{message}</span>
          </div>
        )}

        {status === "idle" && token && (
          <button
            type="button"
            onClick={() => void verify()}
            className="mt-6 inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-violet-700 px-5 text-base font-semibold text-white shadow-lg shadow-violet-700/20 transition hover:bg-violet-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-violet-700 dark:bg-violet-600 dark:hover:bg-violet-500"
          >
            <BadgeCheck size={18} aria-hidden="true" />
            Verify email
          </button>
        )}

        {status === "loading" && (
          <div role="status" className="mt-6 flex justify-center" aria-label="Verifying email">
            <LoaderCircle className="animate-spin text-violet-700 dark:text-violet-300" size={24} aria-hidden="true" />
          </div>
        )}

        {succeeded && (
          <Link
            href="/login"
            className="mt-6 inline-flex h-12 w-full items-center justify-center rounded-xl bg-violet-700 px-5 text-base font-semibold text-white shadow-lg shadow-violet-700/20 transition hover:bg-violet-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-violet-700 dark:bg-violet-600 dark:hover:bg-violet-500"
          >
            Continue to ConnectDrive
          </Link>
        )}

        {status === "idle" && !token && (
          <Link
            href="/login"
            className="mt-6 inline-flex h-12 w-full items-center justify-center rounded-xl border border-slate-300 bg-white px-5 text-base font-semibold text-slate-700 transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-violet-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            Back to login
          </Link>
        )}
      </section>
    </main>
  );
}

export default function VerifyContactEmail() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto w-full max-w-md rounded-2xl border border-violet-700/20 bg-white p-8 text-center shadow-xl shadow-slate-900/10 dark:border-slate-800 dark:bg-slate-900">
          <LoaderCircle className="mx-auto animate-spin text-violet-700 dark:text-violet-300" size={24} aria-hidden="true" />
          <p className="mt-3 text-sm text-slate-600 dark:text-slate-400">Loading verification…</p>
        </main>
      }
    >
      <VerifyContactEmailContent />
    </Suspense>
  );
}
