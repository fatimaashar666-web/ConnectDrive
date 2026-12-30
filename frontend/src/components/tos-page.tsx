const termsSections = [
  {
    title: "1. About these terms",
    paragraphs: [
      "These draft terms describe the proposed rules for accessing and using ConnectDrive. They are intended to be completed and approved by ConnectDrive before publication.",
      "By creating an account or using the service after final terms are published, a customer would agree to those terms on behalf of themselves and the organization they represent.",
    ],
  },
  {
    title: "2. The ConnectDrive service",
    paragraphs: [
      "ConnectDrive provides tools for managing customer contact information and coordinating customer communications through supported channels. Available features may change as the service develops.",
      "The final terms should explain any service limits, support commitments, service levels, or paid features that apply to a customer’s account.",
    ],
  },
  {
    title: "3. Accounts and access",
    paragraphs: [
      "Customers should provide accurate account information, keep their sign-in credentials confidential, and promptly report suspected unauthorized access. Customers are responsible for activity carried out through their accounts, subject to applicable law and the final terms.",
      "ConnectDrive should describe how account administrators may invite, manage, and remove other users, and how customers can close an account.",
    ],
  },
  {
    title: "4. Customer content and contact data",
    paragraphs: [
      "Customers retain their rights in the information and materials they submit to ConnectDrive. Customers authorize ConnectDrive to process that content only as needed to provide and maintain the service, subject to the final terms and applicable privacy disclosures.",
      "Customers are responsible for having the rights, notices, and permissions required to upload contact information and communicate with their audiences.",
    ],
  },
  {
    title: "5. Messaging and legal compliance",
    paragraphs: [
      "Customers are responsible for ensuring that their messages, recipient lists, consent practices, and campaign activity comply with the laws and platform rules that apply to them.",
      "Follow the channel-specific requirements that apply to email, Web Push, SMS, and in-app messages, including consent, sender identification, and opt-out requirements.",
    ],
  },
  {
    title: "6. Acceptable use",
    paragraphs: [
      "Customers must not use ConnectDrive to break the law, violate another person’s rights, distribute harmful code, interfere with the service, or attempt to access accounts or systems without authorization.",
      "ConnectDrive should define any further prohibited content or activity and explain how reports of misuse are handled.",
    ],
  },
  {
    title: "7. Privacy and security",
    paragraphs: [
      "The ConnectDrive Privacy Policy should explain what personal information is collected, why it is used, how long it is retained, and how individuals may exercise applicable privacy rights.",
      "The final terms should identify any data processing agreement or security documentation that applies to business customers.",
    ],
  },
  {
    title: "8. Third-party services",
    paragraphs: [
      "Some ConnectDrive features may rely on third-party services or integrations. The final terms should describe how third-party terms, availability, and data handling relate to a customer’s use of those features.",
    ],
  },
  {
    title: "9. Fees and billing",
    paragraphs: [
      "If ConnectDrive offers paid plans, the final terms should state applicable prices, billing periods, taxes, renewal and cancellation rules, and how price changes are communicated. No payment obligations should be inferred from this draft.",
    ],
  },
  {
    title: "10. ConnectDrive materials",
    paragraphs: [
      "ConnectDrive and its licensors retain their rights in the service, software, and branding. Customers receive only the limited access rights described in the final terms; no ownership of ConnectDrive materials is transferred to customers.",
    ],
  },
  {
    title: "11. Availability and changes",
    paragraphs: [
      "The final terms should explain how ConnectDrive may maintain, update, change, suspend, or discontinue parts of the service and what notice, if any, customers will receive.",
    ],
  },
  {
    title: "12. Suspension and termination",
    paragraphs: [
      "The final terms should set out when a customer may stop using the service, when ConnectDrive may restrict or terminate access, and what happens to customer content and outstanding obligations when an account closes.",
    ],
  },
  {
    title: "13. Warranties and liability",
    paragraphs: [
      "Any warranty disclaimers, liability limits, and remedies must be written for ConnectDrive’s service and reviewed for the laws that apply. This draft does not set those limits or replace mandatory legal rights.",
    ],
  },
  {
    title: "14. Governing law and disputes",
    paragraphs: [
      "ConnectDrive must specify the governing law, venue, and dispute process that apply to the agreement. Those details are intentionally left for ConnectDrive to supply and obtain legal review.",
    ],
  },
  {
    title: "15. Changes and contact",
    paragraphs: [
      "The final terms should explain how updates are announced, when they take effect, and how customers can contact ConnectDrive about these terms.",
      "ConnectDrive contact details for legal notices: [Add the approved legal contact and mailing address before publication].",
    ],
  },
];

export default function Tos() {
  return (
    <section className="bg-white px-5 py-14 text-slate-900 sm:py-20 lg:px-8">
      <div className="mx-auto w-full max-w-7xl">
        <div className="mx-auto max-w-4xl border-b border-slate-200 pb-8 sm:pb-10">

            <h1 className="mt-6 text-4xl font-semibold tracking-tight text-slate-950 sm:text-5xl">
                SDK End Use <br />
                License Agreement<br />
                and Terms of Use
            </h1>
            <p className="mt-4 inline-flex px-3 py-1 text-sm font-medium">
            This SDK End User License Agreement and Terms of Use (the “EULA”) sets out the terms under which ConnectDrive, Inc. (“ConnectDrive” or “Company”) agrees to license its proprietary SDK to the Licensee reading and agreeing to this EULA (the “Licensee”). Licensee signifies its agreement to this EULA by clicking through the acceptance mechanism provided by Company (such as an “I Agree” or “I Accept” button), or by engaging in any other legally sufficient behavior to signify acceptance. Please review these terms carefully, because they will bind you with respect to your use of the EULA.
            </p>
                <ol>
                    <li>1. License to the SDK Subject to Licensee’s compliance with these terms, including the Restrictions in Section 2, Company grants Licensee a limited, worldwide, royalty-free, term-limited, non-transferrable, and non-exclusive license to use the SDK within its Applications and websites (collectively the “Properties”), or to use other APIs, web services and other features provided by Company (the SDK and other such features collectively referred to as the “SDK”), in order to send, optimize and manage Web Push notifications to users of its Properties, and to use other related functionality provided within the Properties intended for its use.
                    </li><br />
                    <li><b>2. Restrictions on Licensee’s Use of the SDK.</b> Licensee agrees that its license to the SDK is subject to the following conditions:
                    </li>
                        <ol>
                            <li>1. Absent further agreement by the parties (which may be by email), Licensee will not use the SDK in connection with any App that constitutes or promotes illegal gambling, adult media (i.e., pornography), inflammatory religious content, violence, politically religious agendas and/or any known associations with hate, criminal and/or terrorist activities, discrimination, racism, harassment or hate speech against any individual or group, pirated content or content that violates a party’s intellectual property rights, tobacco products, including e-cigarettes, firearms or ammunition, or any product that is illegal in the jurisdiction in or into which it is sold;
                            </li><br/>
                            <li>2. Licensee will only use the SDK in connection with the Properties that it owns and operates, and shall not sell, sublicense, give, rent, loan, lease, or otherwise make the SDK or its components available to any third party without the Company’s prior express written consent;
                            </li><br/>
                            <li>3. Licensee shall not (i) alter, hide, or remove any copyright, trademark, or other intellectual property rights notice contained in the SDK; (ii) except as required to effectuate the rights granted under sub-section (iii) herein, reverse engineer, decompile, disassemble, or otherwise translate or derive the source code for the SDK, or attempt to do so;. (iii) use the SDK to create any software or service containing any malicious or harmful code; (iv) use the SDK to damage, detrimentally interfere with, surreptitiously intercept, or misappropriate any system or data; (v) use the SDK in violation of applicable law; (vi) circumvent or attempt to circumvent usage limits; or (vii) use the service at excessive levels that would degrade performance for other users
                            </li><br/>
                            <li>4. Licensee may and hereby is permitted to create derivative works of the SDK provided that such derivative works shall be subject to the Modified MIT (Open Source) License available here.
                            </li><br/>
                            <li>5. Licensee acknowledges and agrees that the Company may change the form and nature of the SDK at any time in the Company’s sole discretion without advance notice to Licensee, and that future versions of the SDK may no longer be compatible with any given Property. Licensee acknowledges and agrees that Company may stop (permanently or temporarily) providing the SDK (or any features within the SDK) to Licensee at any time in the Company’s sole discretion without prior notice to Licensee.
                            </li><br/>
                            <li>6. Nothing in this EULA permits Licensee to use any of the Company’s trade names, trademarks, service marks, logos, domain names, or other distinctive brand features without the Company’s prior express written consent.
                            </li><br/>
                        </ol>
                    <li><b>3. Term and Termination.</b> This EULA shall commence as of the Effective Date and shall remain in effect until terminated as provided herein. Either Party may terminate this EULA for any reason or for no reason at all without notice. The Company may terminate your subscription to the Free Services due to your inactivity or for exceeding storage and compute limitations, and for using a premium integration without being on a Professional or Enterprise plan. Notwithstanding the foregoing, the Company may terminate this EULA immediately without notice to Licensee in the event the Company believes Licensee has breached Section 2 or 4 herein. Upon termination of this EULA, the license granted to the SDK pursuant to Section 1 shall immediately terminate and Licensee shall no longer have any rights to use the SDK. Licensee understands, however, that the collection of data by the SDK through Properties on which it is already integrated, and its use for purposes set forth herein, may continue until End Users have (a) removed or disabled the SDK (or any application that integrates the SDK) from their respective devices, or any application that integrates the SDK from your device, or (b) limited such data collection through applicable device settings in a manner that is communicated to Company.
                    </li>
                </ol>

        </div>

        <article className="mx-auto max-w-4xl py-8 sm:py-10">
          <div className="space-y-8 sm:space-y-10">
            {termsSections.map((section) => (
              <section key={section.title}>
                <h2 className="text-xl font-semibold tracking-tight text-slate-950 sm:text-2xl">
                  {section.title}
                </h2>
                <div className="mt-3 space-y-4 text-base leading-7 text-slate-700 sm:leading-8">
                  {section.paragraphs.map((paragraph) => (
                    <p key={paragraph}>{paragraph}</p>
                  ))}
                </div>
              </section>
            ))}
          </div>
        </article>
      </div>
    </section>
  );
}
