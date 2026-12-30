import {
  Users,
  Layers3,
  Send,
  BarChart3,
  ArrowRight,
} from "lucide-react";

const features = [
  {
    icon: Users,
    title: "Know your audience",
    description:
      "Bring customer profiles, identities, and engagement history together in one unified workspace.",
    color: "bg-blue-50 text-blue-600",
  },
  {
    icon: Layers3,
    title: "Smart segmentation",
    description:
      "Create meaningful audience segments using customer attributes, behavior, and custom events.",
    color: "bg-violet-50 text-violet-600",
  },
  {
    icon: Send,
    title: "Campaign automation",
    description:
      "Build, schedule, and deliver personalized campaigns across your customer communication channels.",
    color: "bg-cyan-50 text-cyan-700",
  },
  {
    icon: BarChart3,
    title: "Actionable analytics",
    description:
      "Understand delivery performance and campaign engagement with clear reporting.",
    color: "bg-emerald-50 text-emerald-600",
  },
];

export default function Features() {
  return (
    <section id="features" className="px-5 py-24 lg:px-8 lg:py-28">
      <div className="mx-auto max-w-7xl">
        <div className="max-w-3xl">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-600">
              Built for better engagement
            </p>

            <h2 className="mt-4 text-3xl font-bold tracking-[-0.04em] text-slate-950 sm:text-4xl lg:text-5xl">
              Everything you need to
              <br className="hidden sm:block" /> <span className="text-violet-700">grow customer relationships.</span>
            </h2>
          <p className="mt-5 max-w-2xl text-sm leading-7 text-slate-500">
            From your first customer contact to your next successful campaign,
            ConnectDrive brings the essential tools into one connected platform.
          </p>
        </div>

        <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((feature, index) => (
            <article
              key={feature.title}
              className={`group rounded-2xl p-6 transition ${index % 2 === 0 ? "border border-blue-700/20 bg-blue-600/20 hover:border-blue-800/90 hover:bg-blue-700/85" : "border border-violet-700/20 bg-violet-600/20 hover:border-violet-800/90 hover:bg-violet-700/85"}`}
            >
              <div
                className={`flex h-12 w-12 items-center justify-center rounded-xl ${feature.color}`}
              >
                <feature.icon size={22} />
              </div>

              <p className="mt-7 text-[10px] font-bold tracking-[0.15em] text-slate-400 group-hover:text-white">
                0{index + 1}
              </p>

              <h3 className="mt-2 text-lg font-bold tracking-tight text-slate-900 group-hover:text-white">
                {feature.title}
              </h3>

              <p className="mt-3 text-sm leading-7 text-slate-500 group-hover:text-white">
                {feature.description}
              </p>

              <div className="mt-6 flex items-center gap-1 text-xs font-semibold text-blue-600 opacity-0 transition group-hover:text-white group-hover:opacity-100">
                Explore feature
                <ArrowRight size={13} />
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
