import Link from "next/link";
import { CheckCircle2, Mail, ShieldCheck } from "lucide-react";
import Header from "@/components/layout/header";
import Footer from "@/components/layout/footer";

const customerRequirements = [
  "Use ConnectDrive only for lawful communications and activities that you are authorized to carry out.",
  "Provide the notices and obtain the permissions required before collecting contact details, uploading recipient data, or sending messages.",
  "Keep records that reasonably show where recipient data came from and the basis for contacting each recipient.",
  "Identify yourself accurately in messages and honor unsubscribe, opt-out, browser permission, and other recipient preferences promptly.",
  "Protect account credentials, restrict workspace access to authorized people, and promptly report suspected misuse or unauthorized access.",
  "Ensure your content, links, sender identity, and use of third-party material do not violate another person’s rights or applicable provider rules.",
];

const prohibitedActivities = [
  "Sending spam, bulk unsolicited messages, deceptive promotions, phishing messages, or communications that disguise the sender or their purpose.",
  "Using purchased, rented, scraped, harvested, or otherwise unauthorized recipient lists, or using ConnectDrive to generate or verify addresses without permission.",
  "Impersonating a person or organization, forging message or sender information, or misleading recipients about an offer, product, or relationship.",
  "Violating applicable laws, regulations, privacy rights, intellectual property rights, or the terms of a messaging, browser, carrier, or hosting provider.",
  "Uploading or distributing malware, harmful code, or content intended to compromise devices, accounts, networks, or data.",
  "Attempting unauthorized access, probing or disrupting ConnectDrive or its providers, evading rate or usage limits, or interfering with another customer’s use.",
  "Using the service to harass, threaten, stalk, discriminate against, or unlawfully surveil a person or group.",
  "Using the service for emergency response, life support, or another high-risk activity where service failure could cause serious injury or damage.",
];

const prohibitedContent = [
  "Content that is unlawful, fraudulent, threatening, harassing, hateful, defamatory, or intended to deceive or cause harm.",
  "Content that exploits or endangers children, promotes non-consensual sexual material, or encourages violence or dangerous conduct.",
  "Content that infringes another party’s copyright, trademark, privacy, publicity, or other legal rights.",
  "Malicious code, phishing pages, credential theft, or links designed to compromise a recipient or device.",
  "Sensitive personal information, including health, financial, government identifier, or precise location data, unless ConnectDrive has approved the use in writing and you have the required legal authority and safeguards.",
];

const channelPolicies = [
  {
    title: "Email",
    text: "Send email only to recipients you are permitted to contact. Clearly identify the sender, provide an effective unsubscribe method for marketing messages, and promptly honor opt-out requests.",
  },
  {
    title: "Web push",
    text: "Send browser notifications only in line with the recipient’s permission and applicable browser or platform rules. Do not misrepresent permission prompts or use notifications to evade a recipient’s choices.",
  },
  {
    title: "In-app messages",
    text: "Do not disguise in-app messages as operating-system alerts, security warnings, or other system UI. Make message actions clear and respect applicable privacy and consent requirements.",
  },
  {
    title: "SMS",
    text: "Obtain and retain the required SMS consent, identify the sender, provide a clear opt-out path, and follow applicable carrier and provider rules.",
  },
];

const policySections = [
  {
    title: "1. Scope and shared responsibility",
    paragraphs: [
      "This Acceptable Use Policy applies to ConnectDrive accounts, dashboards, APIs, SDKs, messaging tools, and related services. It supplements the ConnectDrive Terms of Use and Privacy Policy.",
      "ConnectDrive is used to manage recipient data and customer communications. You are responsible for the data and content you submit, the audiences you select, and the messages sent through your account.",
    ],
  },
  {
    title: "2. Customer requirements",
    bullets: customerRequirements,
  },
  {
    title: "3. Prohibited activity",
    intro: "You may not use ConnectDrive to carry out or support any of the following:",
    bullets: prohibitedActivities,
  },
  {
    title: "4. Prohibited content and data",
    intro: "You may not upload, store, send, or link to the following through ConnectDrive:",
    bullets: prohibitedContent,
  },
  {
    title: "5. Channel-specific requirements",
    channels: channelPolicies,
  },
  {
    title: "6. Third-party requirements",
    paragraphs: [
      "Email providers, browsers, carriers, hosting services, and other integrations may impose additional requirements. You must review and follow the terms that apply to the services you use with ConnectDrive.",
      "You are responsible for checking the laws and provider rules that apply to your organization, recipients, message content, and the places where you operate or send communications.",
    ],
  },
  {
    title: "7. Reports and enforcement",
    paragraphs: [
      "ConnectDrive may review reports of suspected misuse and may ask you for information needed to investigate a concern, such as recipient source or consent records.",
      "If ConnectDrive reasonably believes that an account or activity violates this policy or creates a risk to recipients, customers, providers, or the service, ConnectDrive may limit or suspend the relevant activity or account while it investigates or addresses the issue. Where practical, ConnectDrive will provide notice and an opportunity to resolve the issue; urgent risks may require immediate action.",
    ],
  },
  {
    title: "8. Changes to this policy",
    paragraphs: [
      "ConnectDrive may update this policy as the service or provider requirements change. Material changes will be announced by email or through the service before they take effect, unless an earlier change is needed to address a legal, security, or service risk. The effective date shown at the top of this page identifies the current version.",
    ],
  },
];

export default function AupPage() {
  return (
    <main id="top" className="min-h-screen bg-white text-slate-900">
      <Header />

      <section className="relative isolate overflow-hidden border-b border-blue-900 bg-gradient-to-br from-slate-950 via-blue-950 to-slate-900 px-5 py-16 text-white sm:py-20 lg:px-8">
        <div aria-hidden="true" className="pointer-events-none absolute left-1/2 top-0 -z-10 h-[28rem] w-[56rem] -translate-x-1/2 rounded-full bg-gradient-to-r from-blue-700/30 via-indigo-700/30 to-cyan-700/30 blur-3xl" />
        <div className="mx-auto max-w-5xl text-center">
          <span className="inline-flex items-center gap-2 rounded-full border border-blue-300/30 bg-white/10 px-3.5 py-2 text-sm font-semibold text-blue-100 shadow-sm">
            <ShieldCheck size={16} aria-hidden="true" /> Responsible use
          </span>
          <h1 className="mt-6 text-4xl font-semibold tracking-tight text-white sm:text-5xl lg:text-6xl">Acceptable Use Policy</h1>
          <p className="mx-auto mt-5 max-w-3xl text-base leading-7 text-slate-300 sm:text-lg sm:leading-8">
            These rules describe responsible use of ConnectDrive and its customer engagement tools.
          </p>
          <p className="mx-auto mt-5 inline-flex items-center gap-2 rounded-full border border-blue-300/30 bg-white/10 px-3 py-1.5 text-sm font-medium text-blue-100">
            <ShieldCheck size={15} aria-hidden="true" /> Effective December 23, 2026
          </p>
        </div>
      </section>

      <section className="px-5 py-12 sm:py-16 lg:px-8">
        <div className="mx-auto grid max-w-6xl gap-4 md:grid-cols-3">
          {[
            { title: "Respect consent", text: "Contact recipients only when you have the required permission and a lawful basis." },
            { title: "Keep messages clear", text: "Identify your organization and make the purpose and actions in each message understandable." },
            { title: "Protect the platform", text: "Use account access, APIs, and messaging channels without disrupting others or bypassing safeguards." },
          ].map((item) => (
            <article key={item.title} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <CheckCircle2 className="text-emerald-600" size={22} aria-hidden="true" />
              <h2 className="mt-4 text-lg font-semibold text-slate-950">{item.title}</h2>
              <p className="mt-2 text-sm leading-6 text-slate-600">{item.text}</p>
            </article>
          ))}
        </div>
      </section>

      <article className="mx-auto max-w-4xl px-5 pb-16 lg:px-8">
        <div className="border-b border-slate-200 pb-7">
          <p className="text-sm font-semibold uppercase tracking-[0.16em] text-blue-700">ConnectDrive policy</p>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl">Rules for using the service</h2>
          <p className="mt-4 text-base leading-7 text-slate-600">This policy sets the rules for responsible use of ConnectDrive accounts, APIs, SDKs, messaging tools, and related services.</p>
        </div>

        <div className="divide-y divide-slate-200">
          {policySections.map((section) => (
            <section key={section.title} className="py-7">
              <h3 className="text-xl font-semibold tracking-tight text-slate-950">{section.title}</h3>
              {"intro" in section && <p className="mt-3 text-base leading-7 text-slate-700">{section.intro}</p>}
              {"paragraphs" in section && <div className="mt-3 space-y-3 text-base leading-7 text-slate-700">{(section.paragraphs ?? []).map((paragraph) => <p key={paragraph}>{paragraph}</p>)}</div>}
              {"bullets" in section && <ul className="mt-4 list-disc space-y-3 pl-6 text-base leading-7 text-slate-700">{(section.bullets ?? []).map((item) => <li key={item}>{item}</li>)}</ul>}
              {"channels" in section && <div className="mt-4 space-y-4">{(section.channels ?? []).map((channel) => <div key={channel.title}><h4 className="font-semibold text-slate-900">{channel.title}</h4><p className="mt-1 text-base leading-7 text-slate-700">{channel.text}</p></div>)}</div>}
            </section>
          ))}
        </div>

        <div className="mt-5 flex flex-col gap-4 rounded-2xl bg-slate-950 p-6 text-white sm:flex-row sm:items-center sm:justify-between sm:p-8">
          <div>
            <h3 className="text-xl font-semibold">Report suspected misuse</h3>
            <p className="mt-2 text-base leading-7 text-slate-300">Contact ConnectDrive if you believe the service is being used in violation of this policy.</p>
          </div>
          <Link href="/contact" className="inline-flex h-11 shrink-0 items-center justify-center gap-2 rounded-xl bg-blue-500 px-4 text-sm font-semibold text-white transition hover:bg-blue-400">
            <Mail size={16} aria-hidden="true" /> Contact support
          </Link>
        </div>

        <Link href="/tos" className="mt-5 inline-flex text-sm font-semibold text-blue-700 underline-offset-4 hover:underline">Read the draft Terms of Use</Link>
      </article>

      <Footer />
    </main>
  );
}
