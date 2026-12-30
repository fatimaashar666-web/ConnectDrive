"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import axios from "axios";
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  LockKeyhole,
  LoaderCircle,
} from "lucide-react";
import Logo from "@/components/home/logo";
import { resetPassword } from "@/services/auth-service";

function ResetPasswordForm() {
  const token = useSearchParams().get("token");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [feedback, setFeedback] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);

  const isSuccess = feedback?.type === "success";
  const visibleFeedback =
    feedback ??
    (!token
      ? {
          type: "error" as const,
          text: "This reset link is missing its token. Request a new link to continue.",
        }
      : null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFeedback(null);

    if (!token) {
      setFeedback({
        type: "error",
        text: "This reset link is missing its token. Request a new link to continue.",
      });
      return;
    }

    if (password !== confirmPassword) {
      setFeedback({ type: "error", text: "Your passwords do not match." });
      return;
    }

    if (password.trim().length === 0 || password.length < 8 || password.length > 128) {
      setFeedback({
        type: "error",
        text: "Your password must be between 8 and 128 characters and cannot be blank.",
      });
      return;
    }

    setIsLoading(true);
    try {
      const response = await resetPassword(token, password);
      setFeedback({ type: "success", text: response.message });
    } catch (error: unknown) {
      let message = "We couldn’t reset your password. Please try again.";
      if (axios.isAxiosError(error)) {
        const detail: unknown = error.response?.data?.detail;
        if (typeof detail === "string") {
          message = detail;
        } else if (Array.isArray(detail) && typeof detail[0]?.msg === "string") {
          message = detail[0].msg;
        }
      }
      setFeedback({ type: "error", text: message });
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="mx-auto w-full max-w-md">
      <div className="mb-8 flex justify-center">
        <Logo />
      </div>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xl shadow-slate-900/5 sm:p-8">
        <header className="mb-7 text-center">
          <div className="mx-auto mb-5 flex size-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
            {isSuccess ? (
              <CheckCircle2 size={24} aria-hidden="true" />
            ) : (
              <KeyRound size={22} aria-hidden="true" />
            )}
          </div>
          <h1 className="text-3xl font-semibold tracking-tight text-slate-950">
            {isSuccess ? "Password updated" : "Create a new password"}
          </h1>
          <p className="mt-2 text-base leading-6 text-slate-600">
            {isSuccess
              ? "Your password has been reset. You can now log in with your new password."
              : "Choose a new password for your ConnectDrive account. Use 8 to 128 characters."}
          </p>
        </header>

        {visibleFeedback && (
          <div
            role={visibleFeedback.type === "error" ? "alert" : "status"}
            className={`mb-5 flex items-start gap-3 rounded-xl border p-3 text-sm ${
              visibleFeedback.type === "error"
                ? "border-red-200 bg-red-50 text-red-800"
                : "border-emerald-200 bg-emerald-50 text-emerald-900"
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

        {isSuccess ? (
          <Link
            href="/login"
            className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 text-base font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:bg-blue-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          >
            <ArrowLeft size={17} aria-hidden="true" /> Back to login
          </Link>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label
                htmlFor="new-password"
                className="mb-2 block text-sm font-medium text-slate-800"
              >
                New password
              </label>
              <div className="relative">
                <LockKeyhole
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                  size={18}
                  aria-hidden="true"
                />
                <input
                  id="new-password"
                  name="new_password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  required
                  minLength={8}
                  maxLength={128}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  disabled={isLoading || !token}
                  placeholder="At least 8 characters"
                  className="h-12 w-full rounded-xl border border-slate-300 bg-white pl-10 pr-12 text-base text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 disabled:opacity-60"
                />
                <button
                  type="button"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  aria-pressed={showPassword}
                  onClick={() => setShowPassword((visible) => !visible)}
                  disabled={isLoading || !token}
                  className="absolute right-2 top-1/2 flex size-9 -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 transition hover:bg-slate-100 hover:text-slate-800 focus-visible:outline-2 focus-visible:outline-blue-600 disabled:opacity-60"
                >
                  {showPassword ? (
                    <EyeOff size={18} aria-hidden="true" />
                  ) : (
                    <Eye size={18} aria-hidden="true" />
                  )}
                </button>
              </div>
            </div>

            <div>
              <label
                htmlFor="confirm-password"
                className="mb-2 block text-sm font-medium text-slate-800"
              >
                Confirm new password
              </label>
              <div className="relative">
                <LockKeyhole
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                  size={18}
                  aria-hidden="true"
                />
                <input
                  id="confirm-password"
                  name="confirm_password"
                  type={showConfirmPassword ? "text" : "password"}
                  autoComplete="new-password"
                  required
                  minLength={8}
                  maxLength={128}
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  disabled={isLoading || !token}
                  placeholder="Re-enter your new password"
                  className="h-12 w-full rounded-xl border border-slate-300 bg-white pl-10 pr-12 text-base text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 disabled:opacity-60"
                />
                <button
                  type="button"
                  aria-label={
                    showConfirmPassword
                      ? "Hide confirmation password"
                      : "Show confirmation password"
                  }
                  aria-pressed={showConfirmPassword}
                  onClick={() => setShowConfirmPassword((visible) => !visible)}
                  disabled={isLoading || !token}
                  className="absolute right-2 top-1/2 flex size-9 -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 transition hover:bg-slate-100 hover:text-slate-800 focus-visible:outline-2 focus-visible:outline-blue-600 disabled:opacity-60"
                >
                  {showConfirmPassword ? (
                    <EyeOff size={18} aria-hidden="true" />
                  ) : (
                    <Eye size={18} aria-hidden="true" />
                  )}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading || !token}
              className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 text-base font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:bg-blue-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isLoading ? "Updating password…" : "Reset password"}
            </button>
          </form>
        )}

        {!isSuccess && (
          <div className="mt-6 flex justify-center text-sm">
            <Link
              href="/forgot-password"
              className="inline-flex items-center gap-2 font-semibold text-blue-700 underline-offset-4 hover:underline"
            >
              <ArrowLeft size={16} aria-hidden="true" /> Request a new reset link
            </Link>
          </div>
        )}
      </section>
    </main>
  );
}

export default function ResetPassword() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-xl shadow-slate-900/5">
          <LoaderCircle className="mx-auto animate-spin text-blue-600" size={24} aria-hidden="true" />
          <p className="mt-3 text-sm text-slate-600">Loading password reset…</p>
        </main>
      }
    >
      <ResetPasswordForm />
    </Suspense>
  );
}
