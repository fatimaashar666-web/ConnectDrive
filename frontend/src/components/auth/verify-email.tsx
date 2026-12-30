"use client";

import {
  Suspense,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
  type FormEvent,
} from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import axios from "axios";
import {
  AlertCircle,
  ArrowLeft,
  BadgeCheck,
  CheckCircle2,
  LoaderCircle,
  Mail,
} from "lucide-react";
import Logo from "@/components/home/logo";
import { resendVerificationEmail, verifyEmail } from "@/services/auth-service";

const VERIFICATION_EMAIL_KEY = "connectdrive_verification_email";

type VerifyStatus = "ready" | "loading" | "success" | "error";

function subscribeToVerificationEmail(onChange: () => void) {
  window.addEventListener("storage", onChange);
  return () => window.removeEventListener("storage", onChange);
}

function getStoredVerificationEmail() {
  return window.sessionStorage.getItem(VERIFICATION_EMAIL_KEY) ?? "";
}

function getServerVerificationEmail() {
  return "";
}

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token");
  const emailFromQuery = searchParams.get("email") ?? "";
  const storedEmail = useSyncExternalStore(
    subscribeToVerificationEmail,
    getStoredVerificationEmail,
    getServerVerificationEmail,
  );
  const [editedEmail, setEditedEmail] = useState<string | null>(null);
  const email = editedEmail ?? (emailFromQuery || storedEmail);
  const [verificationResult, setVerificationResult] = useState<{
    token: string;
    type: "success" | "error";
    text: string;
  } | null>(null);
  const status: VerifyStatus = !token
    ? "ready"
    : verificationResult?.token !== token
      ? "loading"
      : verificationResult.type;
  const [isResending, setIsResending] = useState(false);
  const [feedback, setFeedback] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);
  const verificationRequest = useRef<{
    token: string;
    promise: ReturnType<typeof verifyEmail>;
  } | null>(null);

  useEffect(() => {
    if (!token) return;

    let isCurrent = true;
    let request = verificationRequest.current;
    if (!request || request.token !== token) {
      request = { token, promise: verifyEmail(token) };
      verificationRequest.current = request;
    }

    request.promise
      .then((response) => {
        if (!isCurrent) return;
        setVerificationResult({
          token,
          type: "success",
          text: response.message,
        });
        window.sessionStorage.removeItem(VERIFICATION_EMAIL_KEY);
      })
      .catch((error: unknown) => {
        if (!isCurrent) return;
        let message = "This verification link is invalid or has expired.";
        if (axios.isAxiosError(error)) {
          const detail: unknown = error.response?.data?.detail;
          if (typeof detail === "string") message = detail;
        }
        setVerificationResult({ token, type: "error", text: message });
      });

    return () => {
      isCurrent = false;
    };
  }, [token]);

  async function handleResend(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isResending || !email.trim()) return;

    setIsResending(true);
    setFeedback(null);
    try {
      const message = await resendVerificationEmail(email.trim().toLowerCase());
      setFeedback({ type: "success", text: message });
    } catch (error: unknown) {
      let message = "We couldn’t send a verification email. Please try again.";
      if (axios.isAxiosError(error)) {
        const detail: unknown = error.response?.data?.detail;
        if (typeof detail === "string") message = detail;
      }
      setFeedback({ type: "error", text: message });
    } finally {
      setIsResending(false);
    }
  }

  const isVerified = status === "success";
  const visibleFeedback =
    feedback ??
    (token && verificationResult?.token === token
      ? { type: verificationResult.type, text: verificationResult.text }
      : null);

  return (
    <main className="mx-auto w-full max-w-md">
      <div className="mb-8 flex justify-center">
        <Logo />
      </div>

      <section className="rounded-2xl border border-violet-700/20 bg-white p-6 shadow-xl shadow-slate-900/10 dark:border-slate-800 dark:bg-slate-900 sm:p-8">
        <header className="mb-7 text-center">
          <div
            className={`mx-auto mb-5 flex size-12 items-center justify-center rounded-2xl ${
              isVerified
                ? "bg-emerald-50 text-emerald-600 dark:bg-emerald-500/10 dark:text-emerald-300"
                : "bg-violet-50 text-violet-700 dark:bg-violet-500/10 dark:text-violet-300"
            }`}
          >
            {isVerified ? (
              <BadgeCheck size={24} aria-hidden="true" />
            ) : (
              <Mail size={22} aria-hidden="true" />
            )}
          </div>
          <h1 className="text-3xl font-semibold tracking-tight text-slate-950 dark:text-white">
            {status === "loading"
              ? "Verifying your email"
              : isVerified
                ? "Email verified"
                : "Verify your email"}
          </h1>
          <p className="mt-2 text-base leading-6 text-slate-600 dark:text-slate-400">
            {status === "loading"
              ? "Please wait while we confirm your email address."
              : isVerified
                ? "Your ConnectDrive account is ready. You can now log in."
                : "Use the link in your email, or request a new verification email."}
          </p>
          {email && (
            <p className="mt-3 break-all rounded-lg bg-slate-50 px-3 py-2 text-sm font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-200">
              {email}
            </p>
          )}
        </header>

        {status === "loading" && (
          <div className="flex justify-center py-3" role="status" aria-label="Verifying">
            <LoaderCircle className="animate-spin text-violet-700 dark:text-violet-300" size={24} aria-hidden="true" />
          </div>
        )}

        {visibleFeedback && status !== "loading" && (
          <div
            role={visibleFeedback.type === "error" ? "alert" : "status"}
            className={`mb-5 flex items-start gap-3 rounded-xl border p-3 text-sm ${
              visibleFeedback.type === "error"
                ? "border-red-200 bg-red-50 text-red-800 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-300"
                : "border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-500/20 dark:bg-emerald-500/10 dark:text-emerald-300"
            }`}
          >
            {visibleFeedback.type === "error" ? (
              <AlertCircle size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
            ) : (
              <CheckCircle2 size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
            )}
            <span>{visibleFeedback.text}</span>
          </div>
        )}

        {!isVerified && status !== "loading" && (
          <form onSubmit={handleResend} className="space-y-5">
            <div>
              <label
                htmlFor="verification-email"
                className="mb-2 block text-sm font-medium text-slate-800 dark:text-slate-200"
              >
                Account email
              </label>
              <div className="relative">
                <Mail
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                  size={18}
                  aria-hidden="true"
                />
                <input
                  id="verification-email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  inputMode="email"
                  required
                  value={email}
                  onChange={(event) => setEditedEmail(event.target.value)}
                  disabled={isResending}
                  placeholder="you@example.com"
                  className="h-12 w-full rounded-xl border border-slate-300 bg-white pl-10 pr-3 text-base text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-violet-600 focus:ring-4 focus:ring-violet-600/10 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800 dark:text-white dark:placeholder:text-slate-500"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={isResending || !email.trim()}
              className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-violet-700 px-4 text-base font-semibold text-white shadow-lg shadow-violet-700/20 transition hover:bg-violet-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-violet-700 disabled:cursor-not-allowed disabled:opacity-60 dark:bg-violet-600 dark:hover:bg-violet-500"
            >
              {isResending ? "Sending email…" : "Resend verification email"}
            </button>
          </form>
        )}

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm">
          <Link
            href={isVerified ? "/login" : "/register"}
            className="inline-flex items-center gap-2 font-semibold text-violet-700 underline-offset-4 hover:underline dark:text-violet-300"
          >
            <ArrowLeft size={16} aria-hidden="true" />
            {isVerified ? "Go to login" : "Back to registration"}
          </Link>
          {!isVerified && (
            <Link
              href="/login"
              className="font-semibold text-slate-600 underline-offset-4 hover:text-violet-700 hover:underline dark:text-slate-400 dark:hover:text-violet-300"
            >
              Log in
            </Link>
          )}
        </div>
      </section>
    </main>
  );
}

export default function VerifyEmail() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto w-full max-w-md rounded-2xl border border-violet-700/20 bg-white p-8 text-center shadow-xl shadow-slate-900/10 dark:border-slate-800 dark:bg-slate-900">
          <LoaderCircle className="mx-auto animate-spin text-violet-700 dark:text-violet-300" size={24} aria-hidden="true" />
          <p className="mt-3 text-sm text-slate-600 dark:text-slate-400">Loading verification…</p>
        </main>
      }
    >
      <VerifyEmailContent />
    </Suspense>
  );
}
