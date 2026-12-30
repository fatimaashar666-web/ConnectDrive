import Link from "next/link";
import { Zap, ArrowRight } from "lucide-react";

export default function Cta() {
  return (
    <section id="pricing" className="px-5 py-24 lg:px-8">
      <div className="mx-auto max-w-5xl rounded-3xl border border-blue-100 bg-gradient-to-br from-blue-50 via-white to-violet-50 px-6 py-16 text-center sm:px-12">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-white text-blue-600 shadow-sm">
          <Zap size={25} />
        </div>

        <h2 className="mx-auto mt-6 max-w-2xl text-3xl font-bold tracking-[-0.04em] text-slate-950 sm:text-4xl">
          Ready to bring every customer connection together?
        </h2>

        <p className="mx-auto mt-4 max-w-xl text-sm leading-7 text-slate-500">
          Build a more connected customer experience with one platform for
          managing contacts, campaigns, and engagement.
        </p>

        <Link
          href="/register"
          className="mt-8 inline-flex h-12 items-center gap-2 rounded-lg bg-blue-600 px-7 text-sm font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:-translate-y-0.5 hover:bg-blue-700"
        >
          Create your account
          <ArrowRight size={16} />
        </Link>

        <p className="mt-4 text-[11px] text-slate-400">
          One workspace. Multiple channels. Connected experiences.
        </p>
      </div>
    </section>
  );
}
