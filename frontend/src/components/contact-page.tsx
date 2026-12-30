"use client";

import type { FormEvent } from "react";
import { ArrowRight, Check, Mail, MessageSquareText, Radio, Users } from "lucide-react";
import Image from "next/image";
import { motion, useReducedMotion } from "framer-motion";
import Header from "@/components/layout/header";
import Footer from "@/components/layout/footer";

const benefits = [
  "See how ConnectDrive fits your customer engagement goals",
  "Explore email, Web Push, in-app messaging, and SMS in one place",
  "Get guidance on a setup that works for your team",
];

const countries = [
  "Afghanistan", "Albania", "Algeria", "Andorra", "Angola", "Antigua and Barbuda", "Argentina", "Armenia", "Australia", "Austria", "Azerbaijan",
  "Bahamas", "Bahrain", "Bangladesh", "Barbados", "Belarus", "Belgium", "Belize", "Benin", "Bhutan", "Bolivia", "Bosnia and Herzegovina", "Botswana", "Brazil", "Brunei", "Bulgaria", "Burkina Faso", "Burundi",
  "Cabo Verde", "Cambodia", "Cameroon", "Canada", "Central African Republic", "Chad", "Chile", "China", "Colombia", "Comoros", "Congo (Congo-Brazzaville)", "Costa Rica", "Côte d'Ivoire", "Croatia", "Cuba", "Cyprus", "Czechia",
  "Democratic Republic of the Congo", "Denmark", "Djibouti", "Dominica", "Dominican Republic",
  "Ecuador", "Egypt", "El Salvador", "Equatorial Guinea", "Eritrea", "Estonia", "Eswatini", "Ethiopia",
  "Fiji", "Finland", "France",
  "Gabon", "Gambia", "Georgia", "Germany", "Ghana", "Greece", "Grenada", "Guatemala", "Guinea", "Guinea-Bissau", "Guyana",
  "Haiti", "Holy See", "Honduras", "Hungary",
  "Iceland", "India", "Indonesia", "Iran", "Iraq", "Ireland", "Israel", "Italy",
  "Jamaica", "Japan", "Jordan",
  "Kazakhstan", "Kenya", "Kiribati", "Kuwait", "Kyrgyzstan",
  "Laos", "Latvia", "Lebanon", "Lesotho", "Liberia", "Libya", "Liechtenstein", "Lithuania", "Luxembourg",
  "Madagascar", "Malawi", "Malaysia", "Maldives", "Mali", "Malta", "Marshall Islands", "Mauritania", "Mauritius", "Mexico", "Micronesia", "Moldova", "Monaco", "Mongolia", "Montenegro", "Morocco", "Mozambique", "Myanmar",
  "Namibia", "Nauru", "Nepal", "Netherlands", "New Zealand", "Nicaragua", "Niger", "Nigeria", "North Korea", "North Macedonia", "Norway",
  "Oman",
  "Pakistan", "Palau", "Palestine", "Panama", "Papua New Guinea", "Paraguay", "Peru", "Philippines", "Poland", "Portugal",
  "Qatar",
  "Romania", "Russia", "Rwanda",
  "Saint Kitts and Nevis", "Saint Lucia", "Saint Vincent and the Grenadines", "Samoa", "San Marino", "São Tomé and Príncipe", "Saudi Arabia", "Senegal", "Serbia", "Seychelles", "Sierra Leone", "Singapore", "Slovakia", "Slovenia", "Solomon Islands", "Somalia", "South Africa", "South Korea", "South Sudan", "Spain", "Sri Lanka", "Sudan", "Suriname", "Sweden", "Switzerland", "Syria",
  "Tajikistan", "Tanzania", "Thailand", "Timor-Leste", "Togo", "Tonga", "Trinidad and Tobago", "Tunisia", "Türkiye", "Turkmenistan", "Tuvalu",
  "Uganda", "Ukraine", "United Arab Emirates", "United Kingdom", "United States", "Uruguay", "Uzbekistan",
  "Vanuatu", "Venezuela", "Vietnam",
  "Yemen",
  "Zambia", "Zimbabwe",
];

function handleDemoRequest(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
  const fields: string[] = [];
  new FormData(event.currentTarget).forEach((value, name) => {
    fields.push(`${name}: ${value}`);
  });
  const subject = encodeURIComponent("ConnectDrive demo request");
  const body = encodeURIComponent(fields.join("\n"));
  window.location.href = `mailto:support@connectdrive.com?subject=${subject}&body=${body}`;
}

const inputClassName =
  "h-12 w-full rounded-xl border border-slate-300 px-3 text-base outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10";

export default function Contact() {
  const reduceMotion = useReducedMotion();

  return (
    <div className="min-h-screen bg-white text-slate-950">
      <Header />
      <main>
        <section className="relative isolate overflow-hidden bg-slate-950 text-white">
          <div aria-hidden="true" className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_15%_20%,rgba(37,99,235,0.42),transparent_45%),radial-gradient(ellipse_at_85%_85%,rgba(14,165,233,0.2),transparent_40%)]" />
          <div className="mx-auto grid max-w-7xl gap-12 px-5 py-16 sm:px-8 sm:py-20 lg:grid-cols-[0.95fr_1.05fr] lg:items-center lg:gap-16 lg:py-24">
            <div className="max-w-2xl">
              <p className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3 py-1.5 text-sm font-medium text-blue-100">
                <MessageSquareText size={16} aria-hidden="true" />
                Talk with the ConnectDrive team
              </p>
              <h1 className="mt-6 text-4xl font-semibold leading-tight tracking-tight sm:text-5xl lg:text-6xl">
                Let&apos;s make every<span className="text-violet-700"> customer connection count.</span>
              </h1>
              <p className="mt-6 max-w-xl text-lg leading-8 text-slate-300">
                Tell us what your team is working toward. We&apos;ll help you explore how
                ConnectDrive can bring your customer messaging together.
              </p>
              <ul className="mt-9 space-y-4">
                {benefits.map((benefit) => (
                  <li key={benefit} className="flex items-start gap-3 text-base text-slate-200">
                    <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-blue-500/20 text-blue-300">
                      <Check size={15} aria-hidden="true" />
                    </span>
                    <span>{benefit}</span>
                  </li>
                ))}
              </ul>
              <div className="mt-12 grid gap-4 border-t border-white/15 pt-7 sm:grid-cols-3">
                <div className="flex items-center gap-3 text-sm text-slate-300"><Radio size={19} className="shrink-0 text-blue-300" aria-hidden="true" /><span className="text-violet-700">Email, Web Push, in-app, and SMS</span></div>
                <div className="flex items-center gap-3 text-sm text-slate-300"><Users size={19} className="shrink-0 text-blue-300" aria-hidden="true" /><span className="text-violet-700">One connected audience</span></div>
                <div className="flex items-center gap-3 text-sm text-slate-300"><Mail size={19} className="shrink-0 text-blue-300" aria-hidden="true" /><span className="text-violet-700">Helpful human support</span></div>
              </div>
              <div className="mt-8 border-t border-white/15 pt-6">
                <h2 className="text-lg font-semibold text-white">Looking for <span className="text-violet-700">support?</span></h2>
                <p className="mt-2 text-sm leading-6 text-slate-300">
                  If you&apos;re having a technical or payment issue, our Support Team is happy to assist you.{" "}
                  <a
                    href="mailto:support@connectdrive.com"
                    className="font-semibold text-blue-300 underline underline-offset-4 transition hover:text-blue-200"
                  >
                    Contact the Support Team.
                  </a>
                </p>
              </div>
            </div>
            <div className="mx-auto w-full max-w-xl rounded-3xl border border-slate-800 bg-black p-6 text-white shadow-2xl shadow-black/20 sm:p-8 lg:p-9">
              <div className="mb-7">
                <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">Schedule a <span className="text-violet-700">demo</span></h2>
                <p className="mt-2 text-sm leading-6 text-slate-300">
                  Share a few details and your email app will open with your request ready to send.
                </p>
              </div>
              <form onSubmit={handleDemoRequest} className="space-y-5">
                <div className="grid gap-5 sm:grid-cols-2">
                  <div>
                    <label htmlFor="first-name" className="mb-2 block text-sm font-medium text-white">First name <span className="text-red-400">*</span></label>
                    <input id="first-name" name="First name" autoComplete="given-name" required className={inputClassName} placeholder="Your first name" />
                  </div>
                  <div>
                    <label htmlFor="last-name" className="mb-2 block text-sm font-medium text-white">Last name <span className="text-red-400">*</span></label>
                    <input id="last-name" name="Last name" autoComplete="family-name" required className={inputClassName} placeholder="Your last name" />
                  </div>
                </div>
                <div>
                  <label htmlFor="work-email" className="mb-2 block text-sm font-medium text-white">Company email <span className="text-red-400">*</span></label>
                  <input id="work-email" name="Work email" type="email" autoComplete="email" required className={inputClassName} placeholder="you@company.com" />
                </div>
                <div className="grid gap-5 sm:grid-cols-2">
                  <div>
                    <label htmlFor="company" className="mb-2 block text-sm font-medium text-white">Company <span className="text-red-400">*</span></label>
                    <input id="company" name="Company" autoComplete="organization" required className={inputClassName} placeholder="Company name" />
                  </div>
                  <div>
                    <label htmlFor="team-size" className="mb-2 block text-sm font-medium text-white">Company size</label>
                    <select id="team-size" name="Team size" defaultValue="" className={`${inputClassName} bg-white text-slate-700`}>
                      <option value="">Select team size</option><option>1–10</option><option>11–50</option><option>51–200</option><option>201–1,000</option><option>1,000+</option>
                    </select>
                  </div>
                </div>
                <div className="grid gap-5 sm:grid-cols-2">
                  <div>
                    <label htmlFor="phone-no" className="mb-2 block text-sm font-medium text-white">Phone number <span className="text-red-400">*</span></label>
                    <input id="phone-no" name="Phone number" type="tel" autoComplete="tel" required className={inputClassName} placeholder="Phone number" />
                  </div>
                  <div>
                    <label htmlFor="country" className="mb-2 block text-sm font-medium text-white">Country</label>
                    <select id="country" name="Country" defaultValue="" required className={`${inputClassName} bg-white text-slate-700`}>
                      <option value="" disabled>Select your country</option>
                      {countries.map((country) => (
                        <option key={country} value={country}>{country}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <div>
                  <label htmlFor="message" className="mb-2 block text-sm font-medium text-white">What would you like to accomplish?</label>
                  <textarea id="message" name="Message" rows={4} className="w-full resize-y rounded-xl border border-slate-300 px-3 py-3 text-base outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10" placeholder="Tell us about your goals or questions." />
                </div>
                <button type="submit" className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 text-base font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:bg-blue-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600">
                  Contact Us <ArrowRight size={17} aria-hidden="true" />
                </button>
                <p className="text-center text-xs leading-5 text-slate-400">
                  Submitting opens your email app. Your request is sent only when you send the email.
                </p>
              </form>
            </div>
          </div>
        </section>
        <div className="border-t border-slate-200 pt-6 pb-8 text-center">
                <p className="text-sm font-medium text-slate-500">
                  Trusted by over a million businesses
                </p>
                <div
                  aria-label="ConnectDrive customer brands"
                  className="mt-5 grid grid-cols-2 items-center justify-items-center gap-x-5 gap-y-6 sm:grid-cols-4"
                >
                  <motion.div initial={reduceMotion ? false : { opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.05 }} whileHover={reduceMotion ? undefined : { y: -4, scale: 1.04 }}>
                    <Image src="/philips.png" alt="Philips" width={500} height={183} className="h-10 w-28 object-contain" />
                  </motion.div>
                  <motion.div initial={reduceMotion ? false : { opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.15 }} whileHover={reduceMotion ? undefined : { y: -4, scale: 1.04 }}>
                    <Image src="/whole-foods-market.png" alt="Whole Foods Market" width={840} height={539} className="h-12 w-24 object-contain" />
                  </motion.div>
                  <motion.div initial={reduceMotion ? false : { opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.25 }} whileHover={reduceMotion ? undefined : { y: -4, scale: 1.04 }}>
                    <Image src="/zynga.png" alt="Zynga" width={300} height={150} className="h-10 w-24 object-contain" />
                  </motion.div>
                  <motion.div initial={reduceMotion ? false : { opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.35 }} whileHover={reduceMotion ? undefined : { y: -4, scale: 1.04 }}>
                    <Image src="/bitcoin.png" alt="Bitcoin.com" width={800} height={263} className="h-10 w-32 object-contain" />
                  </motion.div>
                </div>
              </div>
      </main>

      <Footer />
    </div>
  );
}
