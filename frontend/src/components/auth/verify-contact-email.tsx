"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { BadgeCheck, LoaderCircle, Mail } from "lucide-react";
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
    <main className="rounded-2xl border border-slate-200 bg-white p-7 text-center shadow-xl shadow-slate-900/5 dark:border-slate-800 dark:bg-slate-900 sm:p-9">
      <div className={`mx-auto mb-5 flex size-12 items-center justify-center rounded-xl ${succeeded ? "bg-emerald-50 text-emerald-600 dark:bg-emerald-500/10 dark:text-emerald-300" : "bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300"}`}>
        {succeeded ? <BadgeCheck size={24} aria-hidden="true" /> : <Mail size={22} aria-hidden="true" />}
      </div>
      <h1 className="text-2xl font-semibold text-slate-950 dark:text-white">{succeeded ? "Email verified" : "Verify contact email"}</h1>
      <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">
        {status === "idle" && token ? "Confirm this email address so it can receive email campaigns." : status === "idle" ? "This link does not contain a verification token." : message}
      </p>
      {status === "error" && <p role="alert" className="mt-4 text-sm text-red-700 dark:text-red-300">{message}</p>}
      {status === "idle" && token && <button type="button" onClick={() => void verify()} className="mt-6 inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white hover:bg-blue-700">Verify email</button>}
      {status === "loading" && <div role="status" className="mt-6 flex justify-center"><LoaderCircle className="animate-spin text-blue-600" size={24} aria-label="Verifying email" /></div>}
      {succeeded && <Link href="/login" className="mt-6 inline-flex h-11 items-center justify-center rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white hover:bg-blue-700">Continue to ConnectDrive</Link>}
    </main>
  );
}

export default function VerifyContactEmail() {
  return <Suspense fallback={<div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">Loading verification…</div>}><VerifyContactEmailContent /></Suspense>;
}
