import Link from "next/link";
import {
  ArrowRight,
  BellRing,
  CheckCircle2,
  Clock3,
  FlaskConical,
  GitBranch,
  LifeBuoy,
  PackageCheck,
  ShieldAlert,
} from "lucide-react";
import Footer from "@/components/layout/footer";
import Header from "@/components/layout/header";

const lifecycleStages = [
  {
    icon: FlaskConical,
    title: "Alpha",
    label: "Early development",
    description:
      "An alpha feature is an early version made available to a limited group for exploration and feedback. It may be incomplete, change substantially, or be withdrawn. Alpha features are not intended for production workloads and may have limited support.",
  },
  {
    icon: Clock3,
    title: "Beta",
    label: "Broader evaluation",
    description:
      "A beta feature is more developed and is opened to a wider set of customers for evaluation. It may still have missing capabilities or known issues, and its behavior or interface can change before general availability. Review its release notes before relying on it in important workflows.",
  },
  {
    icon: CheckCircle2,
    title: "Generally available",
    label: "Ready for regular use",
    description:
      "A generally available feature is released for normal customer use and receives ongoing maintenance under ConnectDrive’s applicable support and service terms. Availability does not promise that a feature will remain unchanged indefinitely.",
  },
  {
    icon: ShieldAlert,
    title: "Deprecated",
    label: "Plan a transition",
    description:
      "A deprecated feature is scheduled to be retired. ConnectDrive will provide a notice describing the affected feature, expected timing, and any available migration guidance. Customers should move to a supported option before retirement.",
  },
  {
    icon: PackageCheck,
    title: "End of life",
    label: "No longer supported",
    description:
      "At end of life, a feature is no longer available for supported use. ConnectDrive may stop operating it and providing maintenance, updates, or assistance. Customers should not depend on end-of-life features.",
  },
];

const practices = [
  {
    icon: GitBranch,
    title: "Versioning and compatibility",
    description:
      "ConnectDrive versions APIs, SDKs, and related developer tools independently. Where semantic versioning is used, a major version can introduce incompatible changes. The release notes and documentation for each product describe supported versions and migration steps.",
  },
  {
    icon: BellRing,
    title: "Lifecycle notices",
    description:
      "Keep account contact details current and review ConnectDrive product announcements, documentation, and release notes. When a deprecation affects a particular integration, notices may also be directed to the account or app associated with that integration.",
  },
  {
    icon: LifeBuoy,
    title: "Support by release stage",
    description:
      "The level of support can vary by lifecycle stage. Experimental releases may have limited assistance; generally available products follow the support terms that apply to your account. Contact support if you need help planning a migration.",
  },
];

export default function SoftwareLifeCycle() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      <Header />
      <main id="top">
        <section className="relative isolate overflow-hidden border-b border-blue-900 bg-gradient-to-br from-slate-950 via-blue-950 to-slate-900 px-5 py-16 text-white sm:py-20 lg:px-8">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute left-1/2 top-0 -z-10 h-[28rem] w-[56rem] -translate-x-1/2 rounded-full bg-gradient-to-r from-blue-700/30 via-indigo-700/30 to-cyan-700/30 blur-3xl"
          />
          <div className="mx-auto max-w-5xl text-center">
            <span className="inline-flex items-center gap-2 rounded-full border border-blue-300/30 bg-white/10 px-3.5 py-2 text-sm font-semibold text-blue-100">
              <GitBranch size={16} aria-hidden="true" /> Product lifecycle
            </span>
            <h1 className="mt-6 text-4xl font-semibold tracking-tight text-white sm:text-5xl lg:text-6xl">
              Software Lifecycle Policy
            </h1>
            <p className="mx-auto mt-5 max-w-3xl text-base leading-7 text-slate-300 sm:text-lg sm:leading-8">
              Learn what ConnectDrive release stages mean, how versions are
              managed, and what to expect when a product or feature changes.
            </p>
          </div>
        </section>

        <section className="px-5 py-14 sm:py-20 lg:px-8">
          <div className="mx-auto max-w-6xl">
            <div className="mx-auto max-w-3xl text-center">
              <p className="text-sm font-semibold uppercase tracking-[0.16em] text-blue-700">
                Product launch stages
              </p>
              <h2 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl">
                From early access to retirement
              </h2>
              <p className="mt-4 text-base leading-7 text-slate-600">
                Release stages describe a feature’s maturity and support
                expectations. They are guidance and do not guarantee that a
                feature will be available for a particular period.
              </p>
            </div>

            <div className="mt-10 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {lifecycleStages.map((stage) => (
                <article
                  key={stage.title}
                  className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
                >
                  <div className="flex size-11 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                    <stage.icon size={21} aria-hidden="true" />
                  </div>
                  <p className="mt-5 text-xs font-semibold uppercase tracking-wider text-blue-700">
                    {stage.label}
                  </p>
                  <h3 className="mt-1 text-xl font-semibold tracking-tight text-slate-950">
                    {stage.title}
                  </h3>
                  <p className="mt-3 text-sm leading-6 text-slate-600">
                    {stage.description}
                  </p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section className="border-y border-slate-200 bg-slate-50 px-5 py-14 sm:py-20 lg:px-8">
          <div className="mx-auto max-w-6xl">
            <div className="mx-auto max-w-3xl text-center">
              <p className="text-sm font-semibold uppercase tracking-[0.16em] text-blue-700">
                Versions and communication
              </p>
              <h2 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl">
                Plan changes with confidence
              </h2>
            </div>
            <div className="mt-10 grid gap-4 md:grid-cols-3">
              {practices.map((practice) => (
                <article
                  key={practice.title}
                  className="rounded-2xl border border-slate-200 bg-white p-6"
                >
                  <practice.icon
                    className="text-blue-700"
                    size={22}
                    aria-hidden="true"
                  />
                  <h3 className="mt-4 text-lg font-semibold text-slate-950">
                    {practice.title}
                  </h3>
                  <p className="mt-2 text-sm leading-6 text-slate-600">
                    {practice.description}
                  </p>
                </article>
              ))}
            </div>

            <div className="mt-8 flex flex-col gap-4 rounded-2xl bg-slate-950 p-6 text-white sm:flex-row sm:items-center sm:justify-between sm:p-8">
              <div>
                <h3 className="text-xl font-semibold">
                  Need help with a transition?
                </h3>
                <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-300">
                  Contact the ConnectDrive team for guidance on supported
                  versions and migration options.
                </p>
              </div>
              <Link
                href="/contact"
                className="inline-flex h-11 shrink-0 items-center justify-center gap-2 rounded-xl bg-blue-500 px-4 text-sm font-semibold text-white transition hover:bg-blue-400"
              >
                Contact us <ArrowRight size={16} aria-hidden="true" />
              </Link>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
