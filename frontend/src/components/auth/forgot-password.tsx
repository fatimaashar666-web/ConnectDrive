"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import axios from "axios";
import { AlertCircle, ArrowLeft, CheckCircle2, Mail } from "lucide-react";
import Logo from "@/components/home/logo";
import { requestPasswordReset } from "@/services/auth-service";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [feedback, setFeedback] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsLoading(true);
    setFeedback(null);

    try {
      const response = await requestPasswordReset(email.trim().toLowerCase());
      setFeedback({ type: "success", text: response.message });
    } catch (error: unknown) {
      let message = "We couldn’t send the reset email. Please try again.";
      if (axios.isAxiosError(error)) {
        const detail: unknown = error.response?.data?.detail;
        if (typeof detail === "string") message = detail;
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
            <Mail size={22} aria-hidden="true" />
          </div>
          <h1 className="text-3xl font-semibold tracking-tight text-slate-950">
            Forgot your password?
          </h1>
          <p className="mt-2 text-base leading-6 text-slate-600">
            Enter your account email and we’ll send a password reset link if the
            account is active.
          </p>
        </header>

        {feedback && (
          <div
            role={feedback.type === "error" ? "alert" : "status"}
            className={`mb-5 flex items-start gap-3 rounded-xl border p-3 text-sm ${
              feedback.type === "error"
                ? "border-red-200 bg-red-50 text-red-800"
                : "border-emerald-200 bg-emerald-50 text-emerald-900"
            }`}
          >
            {feedback.type === "error" ? (
              <AlertCircle size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
            ) : (
              <CheckCircle2 size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
            )}
            <span>{feedback.text}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label
              htmlFor="email"
              className="mb-2 block text-sm font-medium text-slate-800"
            >
              Email address
            </label>
            <div className="relative">
              <Mail
                className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                size={18}
                aria-hidden="true"
              />
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                inputMode="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                disabled={isLoading}
                placeholder="you@example.com"
                className="h-12 w-full rounded-xl border border-slate-300 bg-white pl-10 pr-3 text-base text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 disabled:opacity-60"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 text-base font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:bg-blue-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isLoading ? "Sending email…" : "Send reset link"}
          </button>
        </form>

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm">
          <Link
            href="/login"
            className="inline-flex items-center gap-2 font-semibold text-blue-700 underline-offset-4 hover:underline"
          >
            <ArrowLeft size={16} aria-hidden="true" /> Back to login
          </Link>
          <Link
            href="/register"
            className="font-semibold text-slate-600 underline-offset-4 hover:text-blue-700 hover:underline"
          >
            Create account
          </Link>
        </div>
      </section>
    </main>
  );
}
