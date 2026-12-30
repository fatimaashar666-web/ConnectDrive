"use client";

import { ArrowRight, ArrowUpRight, Check, Sparkles } from "lucide-react";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import HeroIllustration from "./hero-illustration";

export default function HeroSection() {
  const reduceMotion = useReducedMotion();

  return (
    <section className="relative isolate overflow-hidden px-5 py-16 sm:py-20 lg:px-8 lg:py-24">
      <div className="pointer-events-none absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_72%_42%,rgba(96,165,250,0.14),transparent_34%),radial-gradient(ellipse_at_88%_68%,rgba(167,139,250,0.13),transparent_30%)]" />
      <motion.div
        aria-hidden="true"
        className="pointer-events-none absolute -right-24 top-0 -z-10 h-[34rem] w-[34rem] rounded-full bg-blue-500/10 blur-[110px]"
        animate={reduceMotion ? undefined : { x: [0, -20, 0], y: [0, 18, 0], scale: [1, 1.08, 1] }}
        transition={{ duration: 12, repeat: Infinity, ease: "easeInOut" }}
      />

      <div className="mx-auto grid max-w-7xl items-center gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:gap-8">
        <div className="relative z-10 mx-auto max-w-xl text-center lg:mx-0 lg:text-left">
          <motion.div
            initial={reduceMotion ? false : { opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55 }}
            className="mb-7 inline-flex items-center gap-2 rounded-full border border-blue-200/70 bg-white/75 px-3.5 py-2 text-xs font-semibold text-blue-700 shadow-sm backdrop-blur-xl"
          >
            <Sparkles size={14} />
            One platform. Every customer connection.
          </motion.div>

          <motion.h1
            initial={reduceMotion ? false : { opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65, delay: 0.08 }}
            className="text-5xl font-bold leading-[1.08] tracking-[-0.055em] text-slate-950 sm:text-6xl lg:text-[68px]"
          >
            Every customer.
            <br />
            <span className="bg-gradient-to-r from-blue-600 via-indigo-600 to-violet-600 bg-clip-text text-transparent">
              Every connection.
            </span>
            <br />
            One platform.
          </motion.h1>

          <motion.p
            initial={reduceMotion ? false : { opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.18 }}
            className="mx-auto mt-6 max-w-lg text-base leading-8 text-slate-500 sm:text-lg lg:mx-0"
          >
            Build meaningful customer relationships with a unified engagement
            platform. Reach your audience through email, web push, in-app
            messaging, and SMS.
          </motion.p>

          <motion.div
            initial={reduceMotion ? false : { opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.28 }}
            className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row lg:justify-start"
          >
            <Link
              href="/register"
              className="inline-flex h-12 items-center justify-center gap-2 rounded-lg bg-blue-600 px-7 text-sm font-semibold text-white shadow-xl shadow-blue-600/20 transition duration-300 hover:-translate-y-1 hover:bg-blue-700 hover:shadow-blue-600/30"
            >
              Start building for free
              <ArrowRight size={16} />
            </Link>
            <Link
              href="#features"
              className="inline-flex h-12 items-center justify-center gap-2 rounded-lg bg-violet-600 px-7 text-sm font-semibold text-white shadow-xl shadow-violet-600/20 transition duration-300 hover:-translate-y-1 hover:bg-violet-700 hover:shadow-violet-600/30"
            >
              Explore the platform
              <ArrowUpRight size={16} />
            </Link>
          </motion.div>

          <motion.div
            initial={reduceMotion ? false : { opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.55, delay: 0.4 }}
            className="mt-7 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-xs text-slate-500 lg:justify-start"
          >
            {["Unified customer profiles", "Targeted campaigns", "Clear analytics"].map((item) => (
              <span key={item} className="flex items-center gap-1.5">
                <Check size={13} className="text-emerald-500" />
                {item}
              </span>
            ))}
          </motion.div>
        </div>

        <HeroIllustration />
      </div>
    </section>
  );
}
