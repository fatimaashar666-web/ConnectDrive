import Link from "next/link";
import { ArrowLeft, ArrowUpRight, Compass } from "lucide-react";

import Footer from "@/components/layout/footer";
import Header from "@/components/layout/header";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Header />

      <main className="relative flex flex-1 items-center overflow-hidden px-5 py-20 lg:px-8">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute left-1/2 top-1/2 h-[34rem] w-[34rem] -translate-x-1/2 -translate-y-1/2 rounded-full bg-blue-500/10 blur-3xl"
        />

        <section className="relative mx-auto w-full max-w-3xl text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border border-slate-700 bg-slate-900 text-blue-300 shadow-lg shadow-black/20">
            <Compass aria-hidden="true" size={30} strokeWidth={1.8} />
          </div>

          <p className="mt-8 text-sm font-bold uppercase tracking-[0.24em] text-blue-300">
            Error 404
          </p>

          <h1 className="mt-4 text-4xl font-bold tracking-tight text-white sm:text-5xl">
            This page is off the map.
          </h1>

          <p className="mx-auto mt-5 max-w-xl text-base leading-7 text-slate-300 sm:text-lg">
            The link may be outdated, or the page may have moved. Let’s get you
            back to ConnectDrive.
          </p>

          <div className="mt-9 flex flex-col justify-center gap-3 sm:flex-row">
            <Link
              href="/"
              className="inline-flex h-12 items-center justify-center gap-2 rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:-translate-y-0.5 hover:bg-blue-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
            >
              <ArrowLeft aria-hidden="true" size={16} />
              Back to home
            </Link>

            <Link
              href="/login"
              className="inline-flex h-12 items-center justify-center gap-2 rounded-lg border border-slate-700 bg-slate-900 px-5 text-sm font-semibold text-slate-100 transition hover:border-slate-600 hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-500"
            >
              Go to your account
              <ArrowUpRight aria-hidden="true" size={16} />
            </Link>
          </div>

          <p className="mt-10 text-sm text-slate-400">
            Need a hand?{" "}
            <a
              href="mailto:support@connectdrive.com"
              className="font-semibold text-blue-300 underline decoration-blue-400/50 underline-offset-4 transition hover:text-blue-200"
            >
              Contact support
            </a>
          </p>
        </section>
      </main>

      <Footer />
    </div>
  );
}
