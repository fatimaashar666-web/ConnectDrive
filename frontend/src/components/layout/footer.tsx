import Logo from "../home/logo";
import { ArrowUp } from "lucide-react";

const socialLinks = [
  {
    label: "LinkedIn",
    href: "https://www.linkedin.com/connectdrive/",
    icon: (
      <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
        <path d="M20.45 20.45h-3.55v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.13 1.44-2.13 2.94v5.67H9.37V9h3.41v1.56h.05c.47-.9 1.63-1.85 3.36-1.85 3.59 0 4.26 2.36 4.26 5.43v6.31ZM5.36 7.43a2.06 2.06 0 1 1 0-4.12 2.06 2.06 0 0 1 0 4.12ZM7.14 20.45H3.58V9h3.56v11.45ZM22.22 0H1.77C.79 0 0 .77 0 1.72v20.56C0 23.23.79 24 1.77 24h20.44c.98 0 1.79-.77 1.79-1.72V1.72C24 .77 23.19 0 22.22 0Z" />
      </svg>
    ),
  },
  {
    label: "Facebook",
    href: "https://www.facebook.com/connectdriveapp/",
    icon: (
      <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
        <path d="M24 12.07C24 5.4 18.63 0 12 0S0 5.4 0 12.07C0 18.1 4.39 23.1 10.13 24v-8.44H7.08v-3.49h3.05V9.4c0-3.03 1.79-4.7 4.54-4.7 1.31 0 2.68.24 2.68.24v2.97h-1.51c-1.49 0-1.95.93-1.95 1.88v2.28h3.32l-.53 3.49h-2.79V24C19.61 23.1 24 18.1 24 12.07Z" />
      </svg>
    ),
  },
  {
    label: "Instagram",
    href: "https://www.instagram.com/connectdrive/",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
        <rect x="3" y="3" width="18" height="18" rx="5" />
        <circle cx="12" cy="12" r="4" />
        <circle cx="18" cy="6" r=".8" fill="currentColor" stroke="none" />
      </svg>
    ),
  },
  {
    label: "Twitter",
    href: "https://twitter.com/connectdrive",
    icon: (
      <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
        <path d="M18.9 2H22l-6.78 7.75L23.2 22h-6.25l-4.9-7.43L5.54 22H2.4l7.25-8.29L1.8 2h6.41l4.43 6.76L18.9 2Zm-1.1 18h1.73L7.27 3.9H5.41L17.8 20Z" />
      </svg>
    ),
  },
];

const policyLinks = [
  { label: "Security & privacy", href: "/privacy" },
  { label: "Terms of use", href: "/tos" },
  { label: "Acceptable use policy", href: "/aup" },
  {
    label: "Software lifecycle policy",
    href: "/software-lifecycle-policy",
  },
  {
    label: "Contact support",
    href: "mailto:support@connectdrive.com",
  },
];

export default function Footer() {
  return (
    <footer className="bg-slate-50 text-slate-900">
      <div className="border-t border-slate-200 px-5 pt-8 pb-8 sm:px-8 lg:px-12 dark:border-slate-800">
        <div className="flex w-full flex-col items-center gap-8 text-center">
          <div className="flex w-full max-w-2xl flex-col items-center">
            <Logo />
            <p className="mt-4 leading-7 text-violet-700 dark:text-violet-400">
              ConnectDrive brings email, Web Push, in-app messaging, and SMS together
            </p>
            <p className="text-sm leading-6 text-violet-600 dark:text-violet-400">
              for customer engagement.
            </p>
            <nav aria-label="Social media" className="mt-5 flex flex-wrap items-center justify-center gap-3">
              {socialLinks.map(({ label, href, icon }) => (
                <a
                  key={label}
                  href={href}
                  aria-label={label}
                  className="flex size-10 items-center justify-center rounded-full border border-slate-200 text-slate-600 transition hover:border-blue-500 hover:text-blue-600 dark:border-slate-700 dark:text-slate-300 dark:hover:border-blue-400 dark:hover:text-blue-300"
                >
                  <span className="size-[18px]">{icon}</span>
                </a>
              ))}
            </nav>
          </div>
        </div>
        <div className="mt-8 flex w-full flex-col items-center justify-center gap-6">
          <nav aria-label="Policies" className="w-full">
            <ul className="flex flex-wrap justify-center gap-x-6 gap-y-3">
              {policyLinks.map(({ label, href }) => (
                <li key={label}>
                  <a
                    href={href}
                    className="text-base text-slate-600 transition hover:text-blue-700 dark:text-slate-400 dark:hover:text-blue-300"
                  >
                    {label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </div>
      <div className="flex flex-col justify-between gap-4 border-t border-violet-600 bg-violet-700 px-5 pt-6 pb-6 text-sm text-white sm:flex-row sm:items-center sm:px-8 lg:px-12">
        <p>© 2026 ConnectDrive. All rights reserved.</p>
        <a
          href="#top"
          className="inline-flex w-fit items-center gap-2 font-medium text-white transition hover:text-violet-200"
        >
          Back to top <ArrowUp size={15} aria-hidden="true" />
        </a>
      </div>
    </footer>
  );
}
