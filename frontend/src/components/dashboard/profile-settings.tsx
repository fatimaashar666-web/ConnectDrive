"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import axios from "axios";
import {
  AlertCircle,
  BadgeCheck,
  CheckCircle2,
  LoaderCircle,
  LockKeyhole,
  Mail,
  UserRound,
} from "lucide-react";
import {
  changeMyPassword,
  getCurrentUser,
  sendMyVerificationEmail,
  updateMyProfile,
} from "@/services/auth-service";
import type { UserResponse } from "@/types/user";
type Feedback = { type: "success" | "error"; text: string };
type FeedbackMessageProps = { feedback: Feedback };

function getErrorMessage(error: unknown, fallback: string) {
  if (axios.isAxiosError(error)) {
    const detail: unknown = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && typeof detail[0]?.msg === "string") {
      return detail[0].msg;
    }
  }
  return fallback;
}

const inputClassName =
  "mt-2 h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 disabled:bg-slate-100 disabled:text-slate-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:disabled:bg-slate-800";

export default function ProfileSettings() {
  const router = useRouter();
  const [user, setUser] = useState<UserResponse | null>(null);
  const [fullName, setFullName] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [isSavingProfile, setIsSavingProfile] = useState(false);
  const [isChangingPassword, setIsChangingPassword] = useState(false);
  const [isSendingVerification, setIsSendingVerification] = useState(false);
  const [profileFeedback, setProfileFeedback] = useState<Feedback | null>(null);
  const [passwordFeedback, setPasswordFeedback] = useState<Feedback | null>(null);
  const [verificationFeedback, setVerificationFeedback] = useState<Feedback | null>(null);

  useEffect(() => {
    let isCurrent = true;
    getCurrentUser()
      .then((profile) => {
        if (!isCurrent) return;
        setUser(profile);
        setFullName(profile.full_name);
      })
      .catch((error: unknown) => {
        if (isCurrent) {
          setProfileFeedback({
            type: "error",
            text: getErrorMessage(error, "Unable to load your profile. Please refresh the page."),
          });
        }
      })
      .finally(() => {
        if (isCurrent) setIsLoading(false);
      });
    return () => {
      isCurrent = false;
    };
  }, []);

  async function handleProfileSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setProfileFeedback(null);
    setIsSavingProfile(true);
    try {
      const updatedUser = await updateMyProfile({ full_name: fullName.trim() });
      setUser(updatedUser);
      setFullName(updatedUser.full_name);
      setProfileFeedback({ type: "success", text: "Your profile information has been updated." });
    } catch (error: unknown) {
      setProfileFeedback({ type: "error", text: getErrorMessage(error, "Unable to update your profile. Please try again.") });
    } finally {
      setIsSavingProfile(false);
    }
  }

  async function handlePasswordSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPasswordFeedback(null);
    const form = event.currentTarget;
    const formData = new FormData(form);
    const currentPassword = String(formData.get("current-password") ?? "");
    const newPassword = String(formData.get("new-password") ?? "");
    const confirmPassword = String(formData.get("confirm-password") ?? "");

    if (newPassword !== confirmPassword) {
      setPasswordFeedback({ type: "error", text: "The new passwords do not match." });
      return;
    }
    if (newPassword.length < 8 || newPassword.length > 128) {
      setPasswordFeedback({ type: "error", text: "Your new password must be between 8 and 128 characters." });
      return;
    }

    setIsChangingPassword(true);
    try {
      await changeMyPassword({ current_password: currentPassword, new_password: newPassword });
      form.reset();
      setPasswordFeedback({ type: "success", text: "Password changed. Your other sessions have been signed out; please log in again." });
      window.setTimeout(() => {
        router.replace("/login?passwordChanged=1");
        router.refresh();
      }, 1200);
    } catch (error: unknown) {
      setPasswordFeedback({ type: "error", text: getErrorMessage(error, "Unable to change your password. Please try again.") });
    } finally {
      setIsChangingPassword(false);
    }
  }

  async function handleSendVerification() {
    setVerificationFeedback(null);
    setIsSendingVerification(true);
    try {
      const result = await sendMyVerificationEmail();
      setVerificationFeedback({ type: "success", text: result.message });
    } catch (error: unknown) {
      setVerificationFeedback({ type: "error", text: getErrorMessage(error, "Unable to send a verification email. Please try again.") });
    } finally {
      setIsSendingVerification(false);
    }
  }

  if (isLoading) {
    return (
      <div className="flex min-h-64 items-center justify-center" role="status">
        <LoaderCircle className="animate-spin text-blue-600" size={28} aria-hidden="true" />
        <span className="sr-only">Loading profile</span>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-7">
      <header>
        <p className="text-sm font-semibold text-blue-700 dark:text-blue-300">Account settings</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950 dark:text-white sm:text-4xl">Profile</h1>
        <p className="mt-2 text-base leading-7 text-slate-600 dark:text-slate-400">
          Update your personal information, email verification, and password.
        </p>
      </header>

      {profileFeedback?.type === "error" && !user && (
        <FeedbackMessage feedback={profileFeedback} />
      )}

      {user && (
        <>
          <section className="rounded-2xl border border-violet-700/20 bg-violet-600/20 p-5 shadow-sm sm:p-7">
            <div className="mb-6 flex items-center gap-3">
              <span className="flex size-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">
                <UserRound size={20} aria-hidden="true" />
              </span>
              <div>
                <h2 className="text-lg font-semibold text-slate-950 dark:text-white">Profile information</h2>
                <p className="text-sm text-slate-500 dark:text-slate-400">Edit the name associated with your account.</p>
              </div>
            </div>

            <form onSubmit={handleProfileSubmit} className="space-y-5">
              <div>
                <label htmlFor="profile-name" className="text-sm font-medium text-slate-800 dark:text-slate-200">Full name</label>
                <input id="profile-name" name="full_name" value={fullName} onChange={(event) => setFullName(event.target.value)} autoComplete="name" minLength={2} maxLength={150} required disabled={isSavingProfile} className={inputClassName} />
              </div>
              <div>
                <label htmlFor="profile-email" className="text-sm font-medium text-slate-800 dark:text-slate-200">Email address</label>
                <input id="profile-email" type="email" value={user.email} readOnly disabled className={inputClassName} />
                <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">Email address changes are not available here.</p>
              </div>
              {profileFeedback && <FeedbackMessage feedback={profileFeedback} />}
              <button type="submit" disabled={isSavingProfile || fullName.trim().length < 2} className="inline-flex h-10 items-center justify-center rounded-lg bg-blue-700 px-4 text-sm font-semibold text-white transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60">
                {isSavingProfile ? "Saving..." : "Save profile"}
              </button>
            </form>
          </section>

          <section className="rounded-2xl border border-violet-700/20 bg-violet-600/20 p-5 shadow-sm sm:p-7">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-3">
                <span className={`flex size-10 shrink-0 items-center justify-center rounded-xl ${user.is_email_verified ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-300" : "bg-amber-50 text-amber-700 dark:bg-amber-500/10 dark:text-amber-300"}`}>
                  {user.is_email_verified ? <BadgeCheck size={20} aria-hidden="true" /> : <Mail size={20} aria-hidden="true" />}
                </span>
                <div>
                  <h2 className="text-lg font-semibold text-slate-950 dark:text-white">Email verification</h2>
                  <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
                    {user.is_email_verified ? "Your email address is verified." : "Your email address has not been verified yet."}
                  </p>
                </div>
              </div>
              {user.is_email_verified ? (
                <span className="inline-flex w-fit items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1.5 text-sm font-medium text-emerald-800 dark:bg-emerald-500/10 dark:text-emerald-300">
                  <CheckCircle2 size={16} aria-hidden="true" /> Verified
                </span>
              ) : (
                <div className="flex flex-wrap items-center gap-3 sm:justify-end">
                  <Link href={`/verify-email?email=${encodeURIComponent(user.email)}`} className="text-sm font-semibold text-blue-700 underline underline-offset-4 hover:text-blue-800 dark:text-blue-300 dark:hover:text-blue-200">Verify email</Link>
                  <button type="button" onClick={handleSendVerification} disabled={isSendingVerification} className="inline-flex h-10 items-center justify-center rounded-lg border border-blue-700 bg-blue-700 px-3 text-sm font-semibold text-white transition hover:border-blue-800 hover:bg-blue-800 disabled:cursor-wait disabled:opacity-60">
                    {isSendingVerification ? "Sending..." : "Send verification email"}
                  </button>
                </div>
              )}
            </div>
            {verificationFeedback && <div className="mt-4"><FeedbackMessage feedback={verificationFeedback} /></div>}
          </section>

          <section className="rounded-2xl border border-violet-700/20 bg-violet-600/20 p-5 shadow-sm sm:p-7">
            <div className="mb-6 flex items-center gap-3">
              <span className="flex size-10 items-center justify-center rounded-xl bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                <LockKeyhole size={20} aria-hidden="true" />
              </span>
              <div>
                <h2 className="text-lg font-semibold text-slate-950 dark:text-white">Change password</h2>
                <p className="text-sm text-slate-500 dark:text-slate-400">Use your current password to set a new one.</p>
              </div>
            </div>
            <form onSubmit={handlePasswordSubmit} className="space-y-5">
              <div>
                <label htmlFor="current-password" className="text-sm font-medium text-slate-800 dark:text-slate-200">Current password</label>
                <input id="current-password" name="current-password" type="password" autoComplete="current-password" required disabled={isChangingPassword} className={inputClassName} />
              </div>
              <div>
                <label htmlFor="new-password" className="text-sm font-medium text-slate-800 dark:text-slate-200">New password</label>
                <input id="new-password" name="new-password" type="password" autoComplete="new-password" minLength={8} maxLength={128} required disabled={isChangingPassword} className={inputClassName} />
                <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">Use 8 to 128 characters.</p>
              </div>
              <div>
                <label htmlFor="confirm-password" className="text-sm font-medium text-slate-800 dark:text-slate-200">Confirm new password</label>
                <input id="confirm-password" name="confirm-password" type="password" autoComplete="new-password" minLength={8} maxLength={128} required disabled={isChangingPassword} className={inputClassName} />
              </div>
              {passwordFeedback && <FeedbackMessage feedback={passwordFeedback} />}
              <button type="submit" disabled={isChangingPassword} className="inline-flex h-10 items-center justify-center rounded-lg bg-blue-700 px-4 text-sm font-semibold text-white transition hover:bg-blue-800 disabled:cursor-wait disabled:opacity-60">
                {isChangingPassword ? "Changing password..." : "Change password"}
              </button>
            </form>
          </section>
        </>
      )}
    </div>
  );
}

function FeedbackMessage({ feedback }: FeedbackMessageProps) {
  const isError = feedback.type === "error";
  return (
    <div
      role={isError ? "alert" : "status"}
      className={`flex items-start gap-2 rounded-lg border p-3 text-sm ${isError ? "border-red-200 bg-red-50 text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-200" : "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200"}`}
    >
      {isError ? <AlertCircle size={17} className="mt-0.5 shrink-0" aria-hidden="true" /> : <CheckCircle2 size={17} className="mt-0.5 shrink-0" aria-hidden="true" />}
      <span>{feedback.text}</span>
    </div>
  );
}
