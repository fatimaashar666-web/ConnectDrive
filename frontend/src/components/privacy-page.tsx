import Link from "next/link";
import {
  Database,
  LockKeyhole,
  Mail,
  ShieldCheck,
  UserRound,
} from "lucide-react";
import Footer from "@/components/layout/footer";
import Header from "@/components/layout/header";

const topics = [
  {
    icon: Database,
    title: "Information in ConnectDrive",
    text: "ConnectDrive accounts use profile details such as name and email. The service may also process customer contacts, communication identities, events, segments, campaign content, and web push subscription information that customers choose to add.",
  },
  {
    icon: LockKeyhole,
    title: "How information is used",
    text: "Information is used to provide account access and the customer engagement features requested by the customer, maintain the service, help protect accounts, and respond to support requests. ConnectDrive should document any additional purposes before this policy is published.",
  },
  {
    icon: UserRound,
    title: "Customer responsibilities",
    text: "Customers are responsible for providing appropriate notices and obtaining any permissions required before they upload contact information or send messages through ConnectDrive.",
  },
];

const policySections = [
  {
    title: "Information we process",
    text: "ConnectDrive processes account details and the customer and campaign information submitted through the service. Authentication credentials are handled by the account system. The final policy should specify all information collected automatically, such as usage data, diagnostic records, and device or browser details, if applicable.",
  },
  {
    title: "How we share information",
    text: "Information may be processed by service providers that help operate ConnectDrive, such as infrastructure, email delivery, and supported messaging providers. The final policy should identify the provider categories and explain any other circumstances in which information may be disclosed.",
  },
  {
    title: "Retention and deletion",
    text: "ConnectDrive should state how long each category of information is retained, how customers can request deletion, and what information may need to be retained for security, legal, or operational reasons. Those timelines must be confirmed before publication.",
  },
  {
    title: "Security",
    text: "ConnectDrive should describe the safeguards actually used to protect information, how security issues are reported, and how customers can contact the team with a security concern. This draft makes no certification or compliance claims.",
  },
  {
    title: "Privacy choices and rights",
    text: "Depending on where a person lives, privacy laws may provide rights over their personal information. The final policy should explain how to submit a request, how ConnectDrive verifies the requester, and how customers can manage the information they upload.",
  },
  {
    title: "International processing and children",
    text: "ConnectDrive should document where information may be processed and the safeguards used for cross-border transfers. The policy should also state the service’s intended audience and how information relating to children is handled.",
  },
  {
    title: "Policy updates and contact",
    text: "The final policy should explain how changes are announced, when they take effect, and the contact details for privacy questions and requests.",
  },
];

export default function PrivacyPage() {
  return (
    <main id="top" className="min-h-screen bg-blue-50 text-slate-900">
      <Header />

      <section className="relative isolate overflow-hidden border-b border-blue-900 bg-gradient-to-br from-slate-950 via-blue-950 to-slate-900 px-5 py-16 text-white sm:py-24 lg:px-8">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute left-1/2 top-0 -z-10 h-[28rem] w-[56rem] -translate-x-1/2 rounded-full bg-gradient-to-r from-blue-700/30 via-indigo-700/30 to-cyan-700/30 blur-3xl"
        />
        <div className="mx-auto max-w-7xl">
          <div className="mx-auto max-w-4xl text-center">
            <span className="inline-flex items-center gap-2 rounded-full border border-blue-300/30 bg-white/10 px-3.5 py-2 text-sm font-semibold text-blue-100 shadow-sm">
              <ShieldCheck size={16} aria-hidden="true" />
              Your data deserves careful handling.

            </span>
            <h1 className="mt-6 text-4xl font-semibold tracking-tight text-white sm:text-5xl lg:text-6xl">
              Security and privacy
            </h1>
            <p className="mx-auto mt-5 max-w-3xl text-base leading-7 text-slate-300 sm:text-lg sm:leading-8">
              Customer privacy and data security are important to us and maintaining your trust is one of our highest priorities
            </p>
          </div>

          <div className="mx-auto mt-12 grid max-w-6xl gap-4 md:grid-cols-3">
            {topics.map((topic) => (
              <article
                key={topic.title}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
              >
                <div className="flex size-11 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                  <topic.icon size={21} aria-hidden="true" />
                </div>
                <h2 className="mt-5 text-xl font-semibold tracking-tight text-slate-950">
                  {topic.title}
                </h2>
                <p className="mt-3 text-base leading-7 text-slate-600">
                  {topic.text}
                </p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="px-5 py-14 sm:py-20 lg:px-8 bg-black">
        <article className="mx-auto max-w-4xl">
          <div className="border-b border-slate-200 pb-7">
            <p className="text-sm font-semibold uppercase tracking-[0.16em] text-blue-700">
              ConnectDrive privacy policy
            </p>
            <h2 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl">
              How information is handled
            </h2>
            <p className="mt-4 text-base leading-7 text-slate-600">
              This is an original working draft, not an approved privacy
              statement. ConnectDrive must confirm its practices, legal
              responsibilities, and contact details before relying on it.
            </p>
          </div>

          <div className="divide-y divide-slate-200">
            {policySections.map((section) => (
              <section key={section.title} className="py-7">
                <h3 className="text-xl font-semibold tracking-tight text-slate-950">
                  {section.title}
                </h3>
                <p className="mt-3 text-base leading-7 text-slate-700">
                  {section.text}
                </p>
              </section>
            ))}
          </div>

          <div className="mt-5 flex flex-col gap-4 rounded-2xl bg-slate-950 p-6 text-white sm:flex-row sm:items-center sm:justify-between sm:p-8">
            <div>
              <h3 className="text-xl font-semibold">Privacy questions?</h3>
              <p className="mt-2 text-base leading-7 text-slate-300">
                Contact the ConnectDrive team while the official privacy
                contact is being finalized.
              </p>
            </div>
            <a
              href="mailto:support@connectdrive.com"
              className="inline-flex h-11 shrink-0 items-center justify-center gap-2 rounded-xl bg-blue-500 px-4 text-sm font-semibold text-white transition hover:bg-blue-400"
            >
              <Mail size={16} aria-hidden="true" /> Contact support
            </a>
          </div>

          <p className="mt-8 text-sm leading-6 text-slate-500">
            ConnectDrive should add its legal entity name, effective date,
            retention periods, privacy request process, applicable transfer
            safeguards, and official privacy contact before publishing a final
            version.
          </p>
          <Link
            href="/tos"
            className="mt-5 inline-flex text-sm font-semibold text-blue-700 underline-offset-4 hover:underline"
          >
            Read the draft Terms of Use
          </Link>
        </article>
      </section>

      <Footer />
    </main>
  );
}
