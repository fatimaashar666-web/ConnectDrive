import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  BellRing,
  Check,
  Code2,
  Mail,
  MessageSquareText,
  ShieldCheck,
  UsersRound,
  Workflow,
} from "lucide-react";
import Header from "@/components/layout/header";
import Footer from "@/components/layout/footer";

const quoteFactors = [
  {
    icon: UsersRound,
    title: "Audience size",
    description: "Plan around the number of contacts and customers you reach.",
  },
  {
    icon: MessageSquareText,
    title: "Channel mix",
    description: "Bring email, Web Push, in-app messaging, and SMS into one plan.",
  },
  {
    icon: BarChart3,
    title: "Expected usage",
    description: "Share your estimated campaign volume and engagement needs.",
  },
  {
    icon: ShieldCheck,
    title: "Support needs",
    description: "Tell us about onboarding, access, and operational requirements.",
  },
];

const plans = [
  {
    name: "Free",
    cadence: "Self-service",
    price: "$0",
    period: "/ month",
    description: "For individuals and teams getting started with customer messaging.",
    features: ["All messaging channels", "Basic automation and analytics", "Basic personalization"],
    cta: "Get started",
    href: "/register",
    featured: false,
  },
  {
    name: "Growth",
    cadence: "Self-service",
    price: "Starts at $19",
    period: "/ month",
    description: "For teams building their engagement and adding more channels.",
    features: ["More automation and integrations", "Prioritized support", "Expanded analytics and personalization"],
    cta: "Get started",
    href: "/register",
    featured: true,
  },
  {
    name: "Professional",
    cadence: "Annual plan",
    price: "Custom",
    period: "annual pricing",
    description: "For growing organizations with advanced marketing needs.",
    features: ["Advanced marketing and analytics", "All integrations", "Advanced experiments and permissions"],
    cta: "Contact sales",
    href: "/contact",
    featured: false,
  },
  {
    name: "Enterprise",
    cadence: "Annual plan",
    price: "Custom",
    period: "annual pricing",
    description: "For large organizations running sophisticated campaigns.",
    features: ["Expanded personalization and reporting", "Security and compliance options", "Custom SLA available"],
    cta: "Contact sales",
    href: "/contact",
    featured: false,
  },
];

const planLimits = [
  { category: "Messaging channels", feature: "Email sends", free: "10,000 / month", growth: "20,000 free, then $1.50 / 1,000 sends", professional: "Custom", enterprise: "Custom" },
  { category: "Messaging channels", feature: "In-app messaging", free: "Up to 1,000 monthly active users", growth: "Included", professional: "Custom", enterprise: "Custom" },
  { category: "Messaging channels", feature: "Web push", free: "Up to 10,000 subscribers per send", growth: "$0.004 / web push subscriber", professional: "Custom", enterprise: "Custom" },
  { category: "Messaging channels", feature: "SMS", free: "Available", growth: "Available", professional: "Volume pricing", enterprise: "Volume pricing" },
  { category: "Personalization", feature: "Audience segments", free: "6", growth: "10", professional: "20", enterprise: "Unlimited" },
  { category: "Personalization", feature: "Data tags", free: "6", growth: "10", professional: "100", enterprise: "Unlimited" },
  { category: "Personalization", feature: "Message event retention", free: "—", growth: "30 days", professional: "60 days", enterprise: "90 days" },
  { category: "Audience data", feature: "Contacts", free: "Unlimited", growth: "Unlimited", professional: "Unlimited", enterprise: "Unlimited" }
];

const capabilities = [
  { category: "Messaging channels", icon: BellRing, items: ["Email campaigns", "Web Push notifications", "In-app messages", "SMS campaigns"] },
  { category: "Audience and data", icon: UsersRound, items: ["Contact management", "Dynamic segments", "Custom attributes", "Event tracking"] },
  { category: "Automation and integration", icon: Workflow, items: ["Scheduled campaigns", "SDK and API access", "Webhooks", "Campaign analytics"] },
];

const faqs = [
  {
    question: "How is ConnectDrive pricing determined?",
    answer: "The Free plan is $0 per month. Growth starts at $19 per month, with usage charges for channels such as Web Push, SMS, and email. Professional and Enterprise use custom annual pricing.",
  },
  {
    question: "Which channels can I use?",
    answer: "ConnectDrive supports email, Web Push, in-app messaging, and SMS, alongside contacts, segments, events, and campaign reporting.",
  },
  {
    question: "Can I create an account before speaking with sales?",
    answer: "Yes. The Free plan is self-service. You can also start a Growth account online; contact sales if you need help estimating usage charges.",
  },
  {
    question: "Can I discuss a plan for a larger organization?",
    answer: "Yes. Professional and Enterprise are annual plans with custom pricing. Contact the team to discuss audience size, channels, and rollout requirements.",
  },
];

export default function Pricing() {
  return (
    <main className="min-h-screen overflow-hidden bg-slate-950 text-slate-100">
      <Header />

      <section className="relative px-5 pb-16 pt-16 sm:pt-20 lg:px-8 lg:pb-20">
        <div className="pointer-events-none absolute inset-x-0 top-0 -z-0 mx-auto h-96 max-w-5xl rounded-full bg-blue-500/10 blur-3xl" />
        <div className="relative mx-auto max-w-5xl text-center">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-blue-300">ConnectDrive pricing</p>
          <h1 className="mx-auto mt-4 max-w-4xl text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl">
            The right engagement <br/><span className="text-violet-700">plan for your team</span>
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base leading-7 text-slate-300 sm:text-lg">
            Bring your customer channels together. Tell us about your audience and goals, and we’ll help scope the right ConnectDrive setup.
          </p>
          <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
            <Link href="/contact" className="inline-flex h-12 items-center justify-center gap-2 rounded-lg bg-blue-500 px-6 text-sm font-semibold text-white transition hover:bg-blue-400">
              Talk to sales <ArrowRight size={16} />
            </Link>
            <Link href="/register" className="inline-flex h-12 items-center justify-center rounded-lg border border-violet-700 bg-violet-700 px-6 text-sm font-semibold text-white transition hover:border-violet-600 hover:bg-violet-600">
              Create an account
            </Link>
          </div>
          <p className="mt-4 text-xs text-slate-400">Prices are shown in USD. Growth starts at $19 per month, with usage-based channel charges.</p>
        </div>
      </section>

      <section className="px-5 py-12 lg:px-8">
        <div className="mx-auto max-w-7xl">
          <div className="mb-8 text-center">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-300">Plans</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-white">Start for free and <span className="text-violet-700">scale as you grow</span></h2>
            <p className="mt-3 text-sm text-slate-400">Compare self-service plans with annual plans for larger teams.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {plans.map((plan, index) => (
              <article key={plan.name} className={`flex flex-col rounded-2xl p-5 transition ${index % 2 === 0 ? "border border-blue-700/20 bg-blue-600/20 hover:border-blue-800/90 hover:bg-blue-700/85" : "border border-violet-700/20 bg-violet-600/20 hover:border-violet-800/90 hover:bg-violet-700/85"}`}>
                <p className="text-xs font-semibold uppercase tracking-wider text-blue-300">{plan.cadence}</p>
                <h3 className="mt-3 text-xl font-bold text-white">{plan.name}</h3>
                <p className="mt-4 text-2xl font-bold text-white">{plan.price}<span className="ml-1 text-sm font-normal text-slate-400">{plan.period}</span></p>
                <p className="mt-3 min-h-12 text-sm leading-6 text-slate-400">{plan.description}</p>
                <ul className="mt-5 flex-1 space-y-3 border-t border-slate-800 pt-5">
                  {plan.features.map((feature) => <li key={feature} className="flex gap-2 text-sm text-slate-300"><Check className="mt-0.5 shrink-0 text-emerald-400" size={16} />{feature}</li>)}
                </ul>
                <Link href={plan.href} className={`mt-6 inline-flex h-10 items-center justify-center rounded-lg px-4 text-sm font-semibold transition ${plan.featured ? "bg-blue-500 text-white hover:bg-black" : "border border-slate-700 text-slate-100 hover:border-black hover:bg-black"}`}>{plan.cta}</Link>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="px-5 py-14 lg:px-8">
        <div className="mx-auto max-w-7xl">
          <div className="mx-auto mb-7 max-w-3xl text-center">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-300">Plan limits</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-white">Compare plan <span className="text-violet-700">features</span></h2>
            <p className="mt-3 text-sm text-slate-400">Prices are in USD. Growth channel usage is billed in addition to its platform starting price; annual plans are custom.</p>
          </div>
          <div className="overflow-x-auto rounded-2xl border border-slate-800">
            <table className="w-full min-w-[900px] border-collapse text-left text-sm">
              <thead className="bg-violet-700 text-slate-100"><tr><th className="px-4 py-4">Feature</th><th className="px-4 py-4">Free</th><th className="px-4 py-4">Growth</th><th className="px-4 py-4">Professional</th><th className="px-4 py-4">Enterprise</th></tr></thead>
              <tbody className="divide-y divide-slate-800 bg-slate-950">
                {planLimits.map((item) => <tr key={item.feature} className="align-top"><th scope="row" className="px-4 py-3 font-medium text-blue-300"><span className="mb-1 block text-[10px] font-semibold uppercase tracking-wider text-blue-700">{item.category}</span>{item.feature}</th><td className="px-4 py-3 text-slate-300">{item.free}</td><td className="px-4 py-3 text-slate-300">{item.growth}</td><td className="px-4 py-3 text-slate-300">{item.professional}</td><td className="px-4 py-3 text-slate-300">{item.enterprise}</td></tr>)}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section className="px-5 py-14 lg:px-8">
        <div className="mx-auto max-w-6xl">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-300">A quote that fits</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-white">What shapes <span className="text-violet-700">your pricing?</span></h2>
            <p className="mt-3 text-sm leading-7 text-slate-400">We’ll talk through the details that matter for your customer engagement program.</p>
          </div>
          <div className="mt-9 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {quoteFactors.map(({ icon: Icon, title, description }, index) => (
              <article key={title} className={`rounded-2xl border p-5 transition ${index % 2 === 0 ? "border border-blue-700/20 bg-blue-600/20 hover:border-blue-800/90 hover:bg-blue-700/85" : "border border-violet-700/20 bg-violet-600/20 hover:border-violet-800/90 hover:bg-violet-700/85"}`}>
                <span className="flex size-10 items-center justify-center rounded-xl bg-blue-500/10 text-blue-300"><Icon size={19} /></span>
                <h3 className="mt-4 text-base font-semibold text-white">{title}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-400">{description}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="border-y border-slate-800 bg-slate-900/40 px-5 py-16 lg:px-8">
        <div className="mx-auto max-w-6xl">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-300">Platform overview</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-white">One platform for <span className="text-violet-700">connected engagement</span></h2>
            <p className="mt-3 text-sm leading-7 text-slate-400">Review the capabilities you can use to build your ConnectDrive setup.</p>
          </div>
          <div className="mt-9 grid gap-4 lg:grid-cols-3">
            {capabilities.map(({ category, icon: Icon, items }, index) => (
              <section key={category} className={`rounded-2xl border p-6 transition ${index % 2 === 0 ? "border border-blue-700/20 bg-blue-600/20 hover:border-blue-800/90 hover:bg-blue-700/85" : "border border-violet-700/20 bg-violet-600/20 hover:border-violet-800/90 hover:bg-violet-700/85"}`}>
                <div className="flex items-center gap-3">
                  <span className="flex size-10 items-center justify-center rounded-xl bg-slate-900 text-blue-300"><Icon size={19} /></span>
                  <h3 className="font-semibold text-white">{category}</h3>
                </div>
                <ul className="mt-5 space-y-3">
                  {items.map((item) => <li key={item} className="flex items-start gap-2.5 text-sm text-slate-300"><Check className="mt-0.5 shrink-0 text-emerald-400" size={16} />{item}</li>)}
                </ul>
              </section>
            ))}
          </div>
          <div className="mt-5 flex items-center justify-center gap-2 text-center text-xs text-slate-500"><Mail size={14} /><span>Need a capability for your rollout? <Link href="/contact" className="font-semibold text-blue-300 underline underline-offset-4">Talk with our team</Link>.</span><Code2 size={14} /></div>
        </div>
      </section>

      <section className="px-5 py-16 lg:px-8">
        <div className="mx-auto max-w-4xl">
          <div className="text-center">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-300">Questions</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-white">Frequently asked <span className="text-violet-700">questions</span></h2>
          </div>
          <div className="mt-8 divide-y divide-slate-800 rounded-2xl border border-slate-800 bg-slate-900/60 px-5 sm:px-7">
            {faqs.map(({ question, answer }) => (
              <details key={question} className="group py-5">
                <summary className="cursor-pointer list-none pr-7 text-base font-semibold text-slate-100 marker:hidden">{question}</summary>
                <p className="mt-3 max-w-3xl text-sm leading-7 text-slate-400">{answer}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <section className="px-5 pb-12 pt-4 lg:px-8 lg:pb-16">
        <div className="mx-auto max-w-5xl rounded-3xl border border-blue-400/20 bg-gradient-to-br from-blue-500/15 via-slate-900 to-violet-500/10 px-6 py-12 text-center sm:px-12">
          <h2 className="text-3xl font-bold tracking-tight text-white">Let’s plan your customer <span className="text-violet-700">engagement setup</span></h2>
          <p className="mx-auto mt-3 max-w-xl text-sm leading-7 text-slate-300">Share your channels, audience size, and goals. We’ll help you work out the next step for your team.</p>
          <Link href="/contact" className="mt-6 inline-flex h-11 items-center gap-2 rounded-lg bg-blue-700 px-5 text-sm font-semibold text-white transition hover:bg-blue-500">Talk to sales <ArrowRight size={15} /></Link>
        </div>
      </section>
      <Footer />
    </main>
  );
}
