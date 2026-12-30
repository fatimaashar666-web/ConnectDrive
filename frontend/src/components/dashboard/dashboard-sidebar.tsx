"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
type DashboardSidebarProps = { isOpen: boolean; onNavigate: () => void };

const navigationGroups = [
  {
    label: "Overview",
    links: [{ label: "Dashboard", href: "/dashboard" }],
  },
  {
    label: "Engagement",
    links: [
      { label: "Apps", href: "/apps" },
      { label: "Campaigns", href: "/campaigns" },
      { label: "Contacts", href: "/contacts" },
      { label: "Segments", href: "/segments" },
      { label: "Tags", href: "/tags" },
      { label: "Templates", href: "/templates" },
      { label: "Web Push", href: "/push" },
      { label: "In-app messages", href: "/in-app" },
    ],
  },
  {
    label: "Data & integrations",
    links: [
      { label: "Events", href: "/events" },
      { label: "Event definitions", href: "/event-definitions" },
      { label: "SDK", href: "/sdk" },
      { label: "Webhooks", href: "/webhooks" },
    ],
  },
  {
    label: "Workspace",
    links: [
      { label: "Organization", href: "/organization" },
      { label: "Profile", href: "/profile" },
    ],
  },
];

export default function DashboardSidebar({ isOpen, onNavigate }: DashboardSidebarProps) {
  const pathname = usePathname();

  return (
    <aside
      aria-label="Dashboard navigation"
      className={`fixed inset-y-16 left-0 z-40 w-72 overflow-y-auto border-r border-slate-200 bg-white px-3 py-5 transition-transform dark:border-slate-800 dark:bg-slate-900 lg:sticky lg:top-16 lg:z-0 lg:block lg:h-[calc(100vh-4rem)] lg:w-64 lg:visible lg:translate-x-0 ${isOpen ? "visible translate-x-0" : "invisible -translate-x-full"}`}
    >
      <nav className="space-y-7">
        {navigationGroups.map((group) => (
          <div key={group.label}>
            <h2 className="px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
              {group.label}
            </h2>
            <ul className="mt-2 space-y-1">
              {group.links.map((link) => {
                const isActive = pathname === link.href ||
                  (link.href !== "/dashboard" && pathname.startsWith(`${link.href}/`));
                return (
                  <li key={link.href}>
                    <Link
                      href={link.href}
                      onClick={onNavigate}
                      aria-current={isActive ? "page" : undefined}
                      className={`flex min-h-10 items-center rounded-lg px-3 text-sm font-medium transition ${
                        isActive
                          ? "bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300"
                          : "text-slate-600 hover:bg-slate-100 hover:text-slate-950 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
                      }`}
                    >
                      {link.label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
    </aside>
  );
}
