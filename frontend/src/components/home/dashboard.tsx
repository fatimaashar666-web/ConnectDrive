import {
  BarChart3,
  Bell,
  Command,
  Layers3,
  Mail,
  Radio,
  Send,
  Users,
  Check,
} from "lucide-react";

const navigationItems = [
  { label: "Overview", icon: BarChart3, active: true },
  { label: "Contacts", icon: Users, active: false },
  { label: "Segments", icon: Layers3, active: false },
  { label: "Campaigns", icon: Send, active: false },
  { label: "Templates", icon: Mail, active: false },
];

const stats = [
  { label: "Total contacts", value: "24,892", change: "+12.8%", icon: Users },
  { label: "Campaigns sent", value: "1,284", change: "+8.2%", icon: Send },
  { label: "Delivery rate", value: "98.6%", change: "+2.4%", icon: Radio },
  { label: "Engagement", value: "42.3%", change: "+6.1%", icon: BarChart3 },
];

const recentCampaigns = [
  { name: "Welcome series", channel: "Email", status: "Sent" },
  { name: "Product update", channel: "Push", status: "Sent" },
  { name: "Holiday offer", channel: "SMS", status: "Scheduled" },
];

export default function Dashboard() {
  return (
    <div className="relative mx-auto w-full max-w-[1000px]">
      <div className="absolute -inset-5 rounded-[32px] bg-gradient-to-r from-blue-200/40 via-violet-200/30 to-cyan-200/40 blur-3xl" />

      <div className="relative overflow-hidden rounded-2xl border border-slate-200 bg-white text-left shadow-2xl shadow-slate-900/10">
        <div className="flex h-14 items-center justify-between border-b border-slate-100 px-5">
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-blue-600 text-white">
              <Command size={15} />
            </div>
            <span className="text-sm font-bold text-slate-900">
              ConnectDrive
            </span>
            <span className="ml-2 hidden rounded-md bg-slate-100 px-2 py-1 text-[10px] font-medium text-slate-500 sm:inline">
              WORKSPACE
            </span>
          </div>

          <div className="flex items-center gap-3">
            <Bell size={16} className="text-slate-400" />
            <div className="flex h-7 w-7 items-center justify-center rounded-full bg-blue-100 text-[10px] font-bold text-blue-700">
              CD
            </div>
          </div>
        </div>

        <div className="grid min-h-[360px] grid-cols-1 sm:grid-cols-[175px_1fr]">
          <aside className="hidden border-r border-slate-100 p-4 sm:block">
            <p className="mb-3 px-2 text-[9px] font-bold tracking-[0.15em] text-slate-400">
              WORKSPACE
            </p>

            {navigationItems.map((item) => (
              <div
                key={item.label}
                className={`mb-1 flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-[11px] font-medium ${
                  item.active
                    ? "bg-blue-50 text-blue-700"
                    : "text-slate-500"
                }`}
              >
                <item.icon size={14} />
                {item.label}
              </div>
            ))}

            <p className="mb-3 mt-7 px-2 text-[9px] font-bold tracking-[0.15em] text-slate-400">
              MANAGEMENT
            </p>

            <div className="flex items-center gap-2.5 px-2.5 py-2 text-[11px] text-slate-500">
              <Radio size={14} /> Automations
            </div>
            <div className="flex items-center gap-2.5 px-2.5 py-2 text-[11px] text-slate-500">
              <BarChart3 size={14} /> Analytics
            </div>
          </aside>

          <div className="bg-slate-50/70 p-4 sm:p-6">
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-[10px] text-slate-400">
                  MONDAY, DECEMBER 15
                </p>
                <h3 className="mt-1 text-lg font-bold tracking-tight text-slate-900">
                  Good morning, team!
                </h3>
                <p className="mt-1 text-[11px] text-slate-500">
                  Here&apos;s what&apos;s happening with your audience.
                </p>
              </div>

              <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-[10px] font-medium text-slate-600">
                Last 30 days
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              {stats.map((stat) => (
                <div
                  key={stat.label}
                  className="rounded-xl border border-slate-200/80 bg-white p-3.5"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-slate-500">
                      {stat.label}
                    </span>
                    <stat.icon size={14} className="text-slate-400" />
                  </div>

                  <p className="mt-3 text-xl font-bold tracking-tight text-slate-900">
                    {stat.value}
                  </p>
                  <p className="mt-1 text-[9px] font-semibold text-emerald-600">
                    {stat.change}
                    <span className="font-normal text-slate-400">
                      {" "}vs. last month
                    </span>
                  </p>
                </div>
              ))}
            </div>

            <div className="mt-4 grid gap-3 lg:grid-cols-[1.5fr_1fr]">
              <div className="rounded-xl border border-slate-200/80 bg-white p-4">
                <p className="text-xs font-bold text-slate-800">
                  Campaign performance
                </p>
                <p className="mt-1 text-[10px] text-slate-400">
                  Engagement over time
                </p>

                <div className="mt-5 flex h-[105px] items-end gap-2">
                  {[36, 52, 43, 67, 48, 75, 59, 84, 65, 93, 72, 100, 77, 88, 69, 96].map(
                    (height, index) => (
                      <div
                        key={index}
                        className="flex-1 rounded-t-sm bg-gradient-to-t from-blue-600 to-blue-400"
                        style={{ height: `${height}%` }}
                      />
                    ),
                  )}
                </div>

                <div className="mt-2 flex justify-between text-[9px] text-slate-400">
                  <span>Dec 01</span>
                  <span>Dec 07</span>
                  <span>Dec 15</span>
                  <span>Dec 30</span>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200/80 bg-white p-4">
                <p className="text-xs font-bold text-slate-800">
                  Recent campaigns
                </p>
                <p className="mt-1 text-[10px] text-slate-400">
                  Latest activity
                </p>

                {recentCampaigns.map((campaign) => (
                  <div
                    key={campaign.name}
                    className="mt-4 flex items-center justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-[10px] font-semibold text-slate-700">
                        {campaign.name}
                      </p>
                      <p className="mt-0.5 text-[9px] text-slate-400">
                        {campaign.channel === "push" ? "Web Push" : campaign.channel}
                      </p>
                    </div>

                    <span
                      className={`shrink-0 rounded-full px-2 py-1 text-[8px] font-semibold ${
                        campaign.status === "Sent"
                          ? "bg-emerald-50 text-emerald-600"
                          : "bg-amber-50 text-amber-600"
                      }`}
                    >
                      {campaign.status}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="absolute -bottom-5 -right-3 hidden items-center gap-3 rounded-xl border border-slate-100 bg-white p-3 shadow-xl sm:flex">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
          <Check size={18} />
        </div>
        <div>
          <p className="text-xs font-bold text-slate-800">
            Campaign delivered
          </p>
          <p className="text-[10px] text-slate-400">
            Your message is on its way
          </p>
        </div>
      </div>
    </div>
  );
}
