"use client";

import { motion, useReducedMotion } from "framer-motion";
import {
  ArrowUpRight,
  Activity,
  Bell,
  Check,
  ChevronDown,
  Mail,
  MessageSquareText,
  Radio,
  Send,
  Users,
} from "lucide-react";

const bars = [34, 49, 40, 59, 47, 70, 56, 78, 63, 88, 71, 96];

export default function HeroIllustration() {
  const reduceMotion = useReducedMotion();

  return (
    <div className="relative mx-auto aspect-[1.08/1] w-full max-w-[610px] sm:aspect-[1.2/1] lg:aspect-[1.08/1]">
      <div className="absolute inset-[8%] rounded-full bg-gradient-to-br from-blue-500/20 via-indigo-500/15 to-violet-500/20 blur-[70px]" />
      <motion.div
        aria-hidden="true"
        className="absolute left-[15%] top-[13%] h-3 w-3 rounded-full bg-blue-400 shadow-[0_0_22px_8px_rgba(96,165,250,0.38)]"
        animate={reduceMotion ? undefined : { opacity: [0.45, 1, 0.45], scale: [0.8, 1.2, 0.8] }}
        transition={{ duration: 3.5, repeat: Infinity, ease: "easeInOut" }}
      />
      <motion.div
        aria-hidden="true"
        className="absolute bottom-[15%] right-[12%] h-2.5 w-2.5 rounded-full bg-violet-400 shadow-[0_0_20px_7px_rgba(167,139,250,0.42)]"
        animate={reduceMotion ? undefined : { opacity: [0.4, 1, 0.4], scale: [0.8, 1.15, 0.8] }}
        transition={{ duration: 4, delay: 0.8, repeat: Infinity, ease: "easeInOut" }}
      />

      {/* Analytics dashboard entrance and gentle hover */}
      <motion.div
        initial={reduceMotion ? false : { opacity: 0, y: 34, scale: 0.96, rotate: -1.5 }}
        animate={{ opacity: 1, y: 0, scale: 1, rotate: 0 }}
        transition={{ duration: 0.85, delay: 0.15, ease: [0.2, 0.75, 0.25, 1] }}
        className="absolute left-[8%] right-[7%] top-[17%] overflow-hidden rounded-[22px] border border-white/80 bg-black/75 text-slate-900 shadow-[0_28px_90px_-28px_rgba(39,67,140,0.42)] backdrop-blur-2xl sm:left-[10%] sm:right-[9%]"
      >
        <div className="flex h-12 items-center justify-between border-b border-violet-700 bg-violet-800 px-4 text-white sm:h-14 sm:px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex size-7 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/20">
              <span className="text-[11px] font-bold">C</span>
            </div>
            <span className="text-xs font-bold tracking-tight text-white sm:text-sm">ConnectDrive</span>
          </div>
          <div className="hidden items-center gap-3 xl:flex">
            {["Channels", "How it works", "Pricing"].map((item) => (
              <span key={item} className="whitespace-nowrap text-[8px] font-medium text-violet-100">{item}</span>
            ))}
          </div>
          <div className="flex items-center gap-2">
            <span className="hidden rounded-md bg-black px-2.5 py-1.5 text-[8px] font-semibold text-white shadow-sm lg:inline-flex">Talk to Sales</span>
            <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-blue-600 text-[8px] font-bold text-white">FA</span>
            <span className="hidden whitespace-nowrap text-[8px] font-semibold text-white lg:inline">Fatima Asher</span>
            <ChevronDown size={12} className="text-violet-100" aria-hidden="true" />
          </div>
        </div>

        <div className="p-4 sm:p-5">
          <div className="flex items-end justify-between gap-3">
            <div>
              <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-slate-400">Audience overview</p>
              <p className="mt-1 text-xl font-bold text-violet-400 tracking-tight sm:text-2xl">Engagement at a glance</p>
            </div>
            <span className="mb-0.5 rounded-lg border border-slate-200/80 bg-white/80 px-2.5 py-1.5 text-[9px] text-slate-500">Last 30 days</span>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-2 sm:mt-5 sm:grid-cols-4 sm:gap-2">
            {[
              { label: "Total contacts", value: "24.8k", icon: Users },
              { label: "Campaigns sent", value: "1,284", icon: Send },
              { label: "Delivery rate", value: "98.6%", icon: Radio },
              { label: "Engagement events", value: "42.3k", icon: Activity },
            ].map(({ label, value, icon: Icon }, index) => (
              <div key={label} className="rounded-xl border border-slate-700 bg-[#0f172a] p-2.5 text-slate-100 sm:p-3">
                <div className="flex items-center justify-between gap-1">
                  <span className="text-[8px] text-slate-400 sm:text-[9px]">{label}</span>
                  <Icon className={index === 1 ? "text-violet-500" : "text-blue-500"} size={12} />
                </div>
                <p className="mt-2 text-sm font-bold tracking-tight text-slate-100 sm:text-lg">{value}</p>
                <p className="mt-0.5 text-[8px] font-semibold text-emerald-600">↗ 12.8%</p>
              </div>
            ))}
          </div>

          <div className="mt-3 grid gap-3 sm:mt-4 sm:grid-cols-[1.35fr_1fr]">
          <div className="rounded-xl border border-slate-700 bg-[#0f172a] p-3 text-slate-100 sm:p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-[10px] font-bold text-slate-100 sm:text-xs">Campaign performance</p>
                <p className="mt-0.5 text-[8px] text-slate-400 sm:text-[9px]">Messages engaging your audience</p>
              </div>
              <span className="flex items-center gap-1 text-[8px] font-semibold text-emerald-600 sm:text-[9px]"><ArrowUpRight size={12} /> 18.6%</span>
            </div>
            <div className="mt-3 flex h-[72px] items-end gap-1 sm:h-[88px] sm:gap-1.5">
              {bars.map((height, index) => (
                <motion.div
                  key={index}
                  initial={reduceMotion ? false : { height: "5%", opacity: 0.5 }}
                  animate={{ height: `${height}%`, opacity: 1 }}
                  transition={{ duration: 0.55, delay: 0.5 + index * 0.035, ease: "easeOut" }}
                  className={`flex-1 rounded-t-[3px] ${index > 8 ? "bg-gradient-to-t from-violet-600 to-indigo-400" : "bg-gradient-to-t from-blue-600 to-sky-400"}`}
                />
              ))}
            </div>
            <div className="mt-1.5 flex justify-between text-[7px] text-slate-400 sm:text-[8px]"><span>Dec 01</span><span>Dec 08</span><span>Dec 15</span><span>Dec 30</span></div>
          </div>
          <div className="rounded-xl border border-slate-700 bg-[#0f172a] p-3 text-slate-100 sm:p-4">
            <div className="flex items-center justify-between gap-2">
              <p className="text-[10px] font-bold text-slate-100 sm:text-xs">Recent campaigns</p>
              <span className="text-[7px] text-slate-400 sm:text-[8px]">View all</span>
            </div>
            <div className="mt-2.5 space-y-2.5">
              {[
                { name: "Welcome series", channel: "Email", icon: Mail, color: "text-blue-400" },
                { name: "Product update", channel: "Web Push", icon: Bell, color: "text-violet-400" },
                { name: "Holiday offer", channel: "SMS", icon: MessageSquareText, color: "text-cyan-400" },
              ].map(({ name, channel, icon: Icon, color }) => (
                <div key={name} className="flex min-w-0 items-center gap-2 border-b border-slate-700/70 pb-2 last:border-0 last:pb-0">
                  <span className={`flex size-6 shrink-0 items-center justify-center rounded-md bg-slate-800 ${color}`}><Icon size={11} /></span>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-[8px] font-semibold text-slate-200 sm:text-[9px]">{name}</p>
                    <p className="text-[7px] text-slate-400 sm:text-[8px]">{channel}</p>
                  </div>
                  <span className="size-1.5 shrink-0 rounded-full bg-emerald-400" />
                </div>
              ))}
            </div>
          </div>
          </div>
        </div>
      </motion.div>

      {/* Email notification */}
      <motion.div
        initial={reduceMotion ? false : { opacity: 0, y: 20, scale: 0.92 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.55, delay: 0.45 }}
        className={`absolute left-0 top-[10%] z-10 w-[47%] max-w-[230px] rounded-2xl border border-white/90 bg-white/90 p-3 shadow-[0_20px_55px_-22px_rgba(51,54,119,0.45)] backdrop-blur-2xl sm:left-[-1%] sm:p-3.5 ${reduceMotion ? "" : "hero-float-a"}`}
      >
        <div className="flex items-center gap-2">
          <span className="flex size-8 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-600"><Mail size={15} /></span>
          <div className="min-w-0"><p className="text-[10px] font-bold text-slate-800 sm:text-[11px]">Email campaign</p><p className="text-[8px] text-slate-400 sm:text-[9px]">Just now · Welcome series</p></div>
          <span className="ml-auto size-1.5 shrink-0 rounded-full bg-blue-500" />
        </div>
        <div className="mt-2.5 rounded-lg bg-blue-600 px-2.5 py-2">
          <p className="text-[9px] font-semibold text-white">A little something for you ✨</p>
          <p className="mt-0.5 text-[8px] text-blue-100">Your next great connection starts here.</p>
        </div>
      </motion.div>

      {/* Web Push notification */}
      <motion.div
        initial={reduceMotion ? false : { opacity: 0, x: 22, y: 12 }}
        animate={{ opacity: 1, x: 0, y: 0 }}
        transition={{ duration: 0.55, delay: 0.6 }}
        className={`absolute right-0 top-[37%] z-20 w-[48%] max-w-[240px] rounded-2xl border border-white/90 bg-white/90 p-3 shadow-[0_20px_55px_-22px_rgba(51,54,119,0.45)] backdrop-blur-2xl sm:right-[-1%] sm:p-3.5 ${reduceMotion ? "" : "hero-float-b"}`}
      >
        <div className="flex items-center gap-2">
          <span className="flex size-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-md shadow-violet-500/20"><Bell size={15} /></span>
          <div className="min-w-0 flex-1"><div className="flex items-center justify-between"><p className="text-[10px] font-bold text-slate-800 sm:text-[11px]">ConnectDrive</p><span className="text-[8px] text-slate-400">now</span></div><p className="mt-0.5 text-[9px] font-semibold text-slate-700">Your weekly update is here</p><p className="mt-0.5 line-clamp-2 text-[8px] leading-relaxed text-slate-500">Fresh insights and the latest news, picked just for you.</p></div>
        </div>
      </motion.div>

      {/* In-app message */}
      <motion.div
        initial={reduceMotion ? false : { opacity: 0, y: 20, scale: 0.92 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.55, delay: 0.75 }}
        className={`absolute bottom-[4%] left-0 z-20 w-[48%] max-w-[245px] rounded-2xl border border-white/90 bg-white/90 p-3 shadow-[0_22px_55px_-22px_rgba(44,54,122,0.42)] backdrop-blur-2xl sm:bottom-[3%] sm:left-[6%] sm:p-3.5 ${reduceMotion ? "" : "hero-float-c"}`}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2"><span className="flex size-7 items-center justify-center rounded-lg bg-violet-50 text-violet-600"><MessageSquareText size={14} /></span><p className="text-[9px] font-bold text-slate-700 sm:text-[10px]">In-app message</p></div>
          <span className="rounded-full bg-emerald-200 px-2 py-0.5 text-[7px] font-semibold text-emerald-700">LIVE</span>
        </div>
        <div className="mt-2.5 rounded-lg bg-violet-600 px-2.5 py-2.5">
          <p className="text-[9px] font-bold text-slate-800">Meet your new favorite feature</p>
          <p className="mt-0.5 text-[8px] text-slate-500">A quick tour is ready when you are.</p>
          <div className="mt-2 inline-flex items-center gap-1 rounded-md border border-violet-400 bg-violet-300 px-2 py-1 text-[7px] font-semibold text-violet-900">Take a look <ArrowUpRight size={9} /></div>
        </div>
      </motion.div>

      {/* Delivery toast */}
      <motion.div
        initial={reduceMotion ? false : { opacity: 0, x: 18 }}
        animate={{ opacity: 1, x: 0, y: 0 }}
        transition={{ duration: 0.55, delay: 0.9 }}
        className={`absolute bottom-[11%] right-[1%] z-30 flex items-center gap-2 rounded-xl border border-white/80 bg-white/90 px-2.5 py-2 shadow-[0_16px_40px_-18px_rgba(45,55,110,0.42)] backdrop-blur-xl sm:bottom-[10%] sm:right-0 sm:gap-2.5 sm:px-3 sm:py-2.5 ${reduceMotion ? "" : "hero-float-d"}`}
      >
        <span className="flex size-7 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600"><Check size={14} /></span>
        <div><p className="text-[9px] font-bold text-slate-800 sm:text-[10px]">Message delivered</p><p className="text-[7px] text-slate-400 sm:text-[8px]">Campaign is on its way</p></div>
      </motion.div>
    </div>
  );
}
