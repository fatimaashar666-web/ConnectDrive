import {
  Mail,
  Bell,
  MessageSquare,
  Smartphone,
} from "lucide-react";

const channels = [
  { icon: Mail, label: "Email", color: "text-blue-600", bg: "bg-blue-50" },
  { icon: Bell, label: "Web Push", color: "text-violet-600", bg: "bg-violet-50" },
  { icon: MessageSquare, label: "SMS", color: "text-emerald-600", bg: "bg-emerald-50" },
  { icon: Smartphone, label: "In-app messaging", color: "text-orange-600", bg: "bg-orange-50" },
];

export default function Channels() {
  return (
    <section
      id="channels"
      className="border-y border-slate-100 bg-slate-50/70 px-5 py-16 lg:px-8"
    >
      <div className="mx-auto max-w-6xl">
        <div className="text-center">
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-600">
            Omnichannel engagement
          </p>

          <h2 className="mt-3 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">
            Reach your customers <span className="text-violet-700">wherever they are.</span>
          </h2>

          <p className="mx-auto mt-3 max-w-xl text-sm leading-7 text-slate-500">
            Bring your communication channels together and deliver a consistent
            experience throughout the customer journey.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-2 gap-3 md:grid-cols-4">
          {channels.map((channel) => (
            <div
              key={channel.label}
              className="flex items-center gap-3 rounded-xl border border-blue-700 bg-violet-600/20 p-4 transition hover:border-blue-800 hover:bg-violet-700/85"
            >
              <div
                className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${channel.bg} ${channel.color}`}
              >
                <channel.icon size={19} />
              </div>

              <span className="text-xs font-semibold text-slate-700 sm:text-sm">
                {channel.label}
              </span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
