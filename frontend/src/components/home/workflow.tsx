import Link from "next/link";
import {
  Users,
  Layers3,
  Send,
  BarChart3,
  ChevronRight,
  ArrowRight,
} from "lucide-react";

const steps = [
  {
    icon: Users,
    title: "Unify your contacts",
    description:
      "Organize customer profiles and communication identities.",
  },
  {
    icon: Layers3,
    title: "Define your audience",
    description:
      "Build segments around the people you want to reach.",
  },
  {
    icon: Send,
    title: "Launch your campaigns",
    description:
      "Create targeted messages and deliver across channels.",
  },
  {
    icon: BarChart3,
    title: "Measure your impact",
    description:
      "Track delivery and understand campaign performance.",
  },
];

export default function Workflow() {
  return (
    <section
      id="how-it-works"
      className="bg-slate-950 px-5 py-24 text-white lg:px-8 lg:py-28"
    >
      <div className="mx-auto grid max-w-7xl gap-14 lg:grid-cols-2 lg:items-center">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-400">
            A connected workflow
          </p>

          <h2 className="mt-4 text-3xl font-bold leading-tight tracking-[-0.04em] sm:text-4xl lg:text-5xl">
            From customer data
            <br />
            <span className="text-violet-700">to meaningful action.</span>
          </h2>

          <p className="mt-6 max-w-lg text-sm leading-8 text-slate-400">
            Stop managing disconnected tools. Bring your customer data,
            audience targeting, and campaign delivery into a single workflow
            designed to help your team move faster.
          </p>

          <Link
            href="/register"
            className="mt-8 inline-flex h-11 items-center gap-2 rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white transition hover:bg-blue-500"
          >
            Get started
            <ArrowRight size={15} />
          </Link>
        </div>

        <div className="space-y-3">
          {steps.map((step, index) => (
            <div
              key={step.title}
              className="flex gap-4 rounded-xl border border-violet-700/20 bg-violet-600/20 p-5 transition hover:border-violet-800/90 hover:bg-violet-700/85"
            >
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-blue-500/15 text-blue-400">
                <step.icon size={20} />
              </div>

              <div className="flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-sm font-bold text-white-900">
                    {step.title}
                  </h3>
                  <span className="text-[10px] font-semibold text-slate-500">
                    STEP 0{index + 1}
                  </span>
                </div>

                <p className="mt-1.5 text-xs leading-6 text-slate-400">
                  {step.description}
                </p>
              </div>

              <ChevronRight
                size={17}
                className="mt-1 shrink-0 text-slate-500"
              />
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
