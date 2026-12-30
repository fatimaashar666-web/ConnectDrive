"use client";

import Link from "next/link";
import {
  Activity,
  ArrowRight,
  CheckCheck,
  Megaphone,
  UsersRound,
} from "lucide-react";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getCampaignAnalytics, listCampaigns } from "@/services/campaigns-service";
import { listContacts } from "@/services/contacts-service";
import { getEventAnalytics } from "@/services/events-service";
import {
  Notice,
  WorkspacePicker,
  useWorkspaceScope,
} from "@/components/dashboard/workspace-common";
import type { CampaignAnalytics, CampaignRecord, EventAnalytics, WorkspaceScope } from "@/types/dashboard";

type CampaignPerformance = { campaign: CampaignRecord; analytics: CampaignAnalytics };
type DashboardData = {
  scopeKey: string;
  contactCount: number;
  campaigns: CampaignRecord[];
  performance: CampaignPerformance[];
  eventAnalytics: EventAnalytics;
};
type DashboardSectionPageProps = {
  title: string;
  description: string;
  emptyTitle: string;
  emptyDescription: string;
};

function CurrentDateLabel() {
  const [today, setToday] = useState<Date | null>(null);

  useEffect(() => {
    const timeoutId = window.setTimeout(() => setToday(new Date()), 0);
    return () => window.clearTimeout(timeoutId);
  }, []);

  return today
    ? today.toLocaleDateString(undefined, {
        weekday: "long",
        month: "long",
        day: "numeric",
        year: "numeric",
      })
    : "Today";
}

export function DashboardSectionPage({
  title,
  description,
  emptyTitle,
  emptyDescription,
}: DashboardSectionPageProps) {
  return (
    <div className="space-y-7">
      <header>
        <p className="text-sm font-semibold text-blue-700 dark:text-blue-300">
          <CurrentDateLabel />
        </p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950 dark:text-white">
          {title}
        </h1>
        <p className="mt-2 max-w-3xl text-base leading-7 text-slate-600 dark:text-slate-400">
          {description}
        </p>
      </header>
      <section className="rounded-2xl border border-violet-700/20 bg-violet-600/20 px-6 py-12 text-center shadow-sm sm:px-10">
        <span className="mx-auto flex size-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">
          <Activity size={24} aria-hidden="true" />
        </span>
        <h2 className="mt-5 text-xl font-semibold text-slate-900 dark:text-white">
          {emptyTitle}
        </h2>
        <p className="mx-auto mt-2 max-w-xl text-sm leading-6 text-slate-600 dark:text-slate-400">
          {emptyDescription}
        </p>
      </section>
    </div>
  );
}

const metricCards = [
  { key: "contacts", label: "Total contacts", icon: UsersRound, color: "text-blue-600 dark:text-blue-300" },
  { key: "sent", label: "Campaigns sent", icon: Megaphone, color: "text-violet-600 dark:text-violet-300" },
  { key: "delivery", label: "Delivery rate", icon: CheckCheck, color: "text-emerald-600 dark:text-emerald-300" },
  { key: "engagement", label: "Engagement events", icon: Activity, color: "text-amber-600 dark:text-amber-300" },
] as const;

function formatCount(value: number) {
  return new Intl.NumberFormat().format(value);
}

function campaignDate(campaign: CampaignRecord) {
  const date = campaign.started_at || campaign.scheduled_at || campaign.created_at;
  return new Date(date).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function DashboardOverviewPage() {
  const workspace = useWorkspaceScope();
  const selectedScope = workspace.scope;
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<{ scopeKey: string; message: string } | null>(null);
  const scopeKey = selectedScope
    ? `${selectedScope.organization_id}:${selectedScope.app_id}`
    : "";
  const currentData = data?.scopeKey === scopeKey ? data : null;
  const currentError = error?.scopeKey === scopeKey ? error.message : "";

  useEffect(() => {
    let current = true;
    const scope = selectedScope;
    if (!scope) return () => { current = false; };
    const key = `${scope.organization_id}:${scope.app_id}`;

    async function loadDashboard(activeScope: WorkspaceScope) {
      try {
        const [campaigns, eventAnalytics] = await Promise.all([
          listCampaigns(activeScope),
          getEventAnalytics(activeScope),
        ]);

        const contactPages: Awaited<ReturnType<typeof listContacts>>[] = [];
        let offset = 0;
        while (true) {
          const page = await listContacts({ ...activeScope, limit: 100, offset, status: "active" });
          contactPages.push(page);
          if (page.length < 100) break;
          offset += page.length;
        }
        const contactCount = contactPages.reduce((count, page) => count + page.length, 0);

        const analyticsResults = await Promise.all(
          campaigns.map(async (campaign) => {
            try {
              return {
                campaign,
                analytics: await getCampaignAnalytics(campaign.id, activeScope),
              } satisfies CampaignPerformance;
            } catch {
              return null;
            }
          }),
        );
        const performance = analyticsResults.filter(
          (item): item is CampaignPerformance => item !== null,
        );

        if (current) {
          setData({ scopeKey: key, contactCount, campaigns, performance, eventAnalytics });
          setError(null);
        }
      } catch {
        if (current) {
          setError({ scopeKey: key, message: "Dashboard data could not be loaded. Please try again." });
        }
      }
    }

    void loadDashboard(scope);
    return () => { current = false; };
  }, [selectedScope]);

  const isLoading = Boolean(scopeKey) && !currentData && !currentError;
  const sortedCampaigns = [...(currentData?.campaigns ?? [])].sort((a, b) => {
    const firstDate = new Date(a.started_at || a.scheduled_at || a.created_at).getTime();
    const secondDate = new Date(b.started_at || b.scheduled_at || b.created_at).getTime();
    return secondDate - firstDate;
  });
  const chartRows = [...(currentData?.performance ?? [])]
    .sort((a, b) => new Date(b.campaign.started_at || b.campaign.created_at).getTime() - new Date(a.campaign.started_at || a.campaign.created_at).getTime())
    .slice(0, 6)
    .reverse()
    .map(({ campaign, analytics }) => ({
      name: campaign.name.length > 18 ? `${campaign.name.slice(0, 16)}…` : campaign.name,
      Sent: analytics.sent_count + analytics.delivered_count,
      Delivered: analytics.delivered_count,
    }));
  const totalRecipients = (currentData?.performance ?? []).reduce((sum, item) => sum + item.analytics.total_recipients, 0);
  const totalDelivered = (currentData?.performance ?? []).reduce((sum, item) => sum + item.analytics.delivered_count, 0);
  const sentCampaigns = (currentData?.campaigns ?? []).filter((campaign) => campaign.started_at || campaign.status === "completed").length;
  const deliveryRate = totalRecipients ? (totalDelivered / totalRecipients) * 100 : 0;
  const metricValues: Record<(typeof metricCards)[number]["key"], string> = {
    contacts: currentData ? formatCount(currentData.contactCount) : "—",
    sent: currentData ? formatCount(sentCampaigns) : "—",
    delivery: currentData ? `${deliveryRate.toFixed(1)}%` : "—",
    engagement: currentData ? formatCount(currentData.eventAnalytics.total_events) : "—",
  };

  return (
    <div className="mx-auto max-w-6xl space-y-7">
      <header className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-blue-700 dark:text-blue-300"><CurrentDateLabel /></p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950 dark:text-white sm:text-4xl">
            Good Morning , <span className="text-violet-700">Team !</span>
          </h1>
          <p className="mt-2 max-w-3xl text-base leading-7 text-slate-600 dark:text-slate-400">
            Here&apos;s what&apos;s happening with your audience.
          </p>
        </div>
      </header>

      {workspace.organizations.length > 0 && <section className="rounded-xl border border-violet-800 bg-violet-700 p-4">
        <WorkspacePicker
          organizations={workspace.organizations}
          apps={workspace.apps}
          organizationId={workspace.organizationId}
          appId={workspace.appId}
          onOrganizationChange={workspace.setOrganizationId}
          onAppChange={workspace.setAppId}
        />
      </section>}

      {workspace.loading && <p className="text-sm text-slate-500">Loading your workspace…</p>}
      {workspace.error && <Notice kind="error">{workspace.error}</Notice>}
      {!workspace.loading && workspace.organizations.length === 0 && <Notice kind="info">Create an organization to view dashboard metrics.</Notice>}
      {!workspace.loading && workspace.organizations.length > 0 && workspace.apps.length === 0 && <Notice kind="info">Create an app to view dashboard metrics.</Notice>}
      {currentError && <Notice kind="error">{currentError}</Notice>}

      {workspace.scope && <>
        <section aria-label="Dashboard metrics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {metricCards.map(({ key, label, icon: Icon, color }, index) => (
            <article key={key} className={`rounded-2xl border p-5 transition ${index % 2 === 0 ? "border-blue-700/20 bg-blue-600/20" : "border-violet-700/20 bg-violet-600/20"}`}>
              <div className="flex items-center justify-between gap-4">
                <p className="text-sm font-medium text-slate-600 dark:text-slate-400">{label}</p>
                <Icon className={color} size={20} aria-hidden="true" />
              </div>
              <p className="mt-4 text-3xl font-semibold tracking-tight text-slate-950 dark:text-white">
                {isLoading ? <span className="inline-block h-9 w-24 animate-pulse rounded bg-slate-100 dark:bg-slate-800" /> : metricValues[key]}
              </p>
              {key === "engagement" && <p className="mt-1 text-xs text-slate-500">Events received by this app</p>}
            </article>
          ))}
        </section>

        <section className="grid gap-6 xl:grid-cols-[1.5fr_1fr]">
          <article className="rounded-2xl border border-blue-700/20 bg-blue-600/20 p-5 shadow-sm sm:p-6">
            <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold text-slate-950 dark:text-white">Campaign performance</h2>
                <p className="mt-1 text-sm text-slate-500">Sent and delivered messages from recent campaigns</p>
              </div>
              <Link href="/campaigns" className="inline-flex items-center gap-1 text-sm font-semibold text-blue-700 hover:text-blue-800 dark:text-blue-300">
                View campaigns <ArrowRight size={15} aria-hidden="true" />
              </Link>
            </div>
            {chartRows.length === 0 ? <div className="flex h-64 items-center justify-center text-sm text-slate-500">{isLoading ? "Loading campaign performance…" : "Campaign performance will appear here after campaigns have runs."}</div> : <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartRows} margin={{ top: 8, right: 8, left: -18, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="currentColor" className="text-slate-200 dark:text-slate-700" />
                  <XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fontSize: 12 }} />
                  <YAxis tickLine={false} axisLine={false} tick={{ fontSize: 12 }} allowDecimals={false} />
                  <Tooltip cursor={{ fill: "rgba(148, 163, 184, 0.12)" }} />
                  <Bar dataKey="Sent" fill="#6d28d9" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Delivered" fill="#6d28d9" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
              <div className="mt-2 flex justify-center gap-5 text-xs text-slate-500"><span><i className="mr-1.5 inline-block size-2.5 rounded-sm bg-violet-700" />Sent</span><span><i className="mr-1.5 inline-block size-2.5 rounded-sm bg-violet-700" />Delivered</span></div>
            </div>}
          </article>

          <article className="rounded-2xl border border-violet-700/20 bg-violet-600/20 p-5 shadow-sm sm:p-6">
            <div className="mb-5 flex items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold text-slate-950 dark:text-white">Recent campaigns</h2>
                <p className="mt-1 text-sm text-slate-500">Latest activity for the selected app</p>
              </div>
              <Link href="/campaigns" aria-label="View all campaigns" className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"><ArrowRight size={18} /></Link>
            </div>
            {sortedCampaigns.length === 0 ? <p className="py-12 text-center text-sm text-slate-500">{isLoading ? "Loading campaigns…" : "No campaigns yet."}</p> : <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {sortedCampaigns.slice(0, 5).map((campaign) => (
                <li key={campaign.id} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                  <div className="min-w-0"><p className="truncate text-sm font-semibold text-slate-900 dark:text-slate-100">{campaign.name}</p><p className="mt-1 text-xs text-slate-500">{campaign.channel.toUpperCase()} · {campaignDate(campaign)}</p></div>
                  <span className="shrink-0 rounded-full bg-black px-2.5 py-1 text-xs font-medium capitalize text-white">{campaign.status}</span>
                </li>
              ))}
            </ul>}
          </article>
        </section>
      </>}
    </div>
  );
}
