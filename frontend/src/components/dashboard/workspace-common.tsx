"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import { AlertCircle, LoaderCircle } from "lucide-react";
import { listApps } from "@/services/apps-service";
import { listOrganizations } from "@/services/organization-service";
import type { AppRecord, OrganizationRecord, WorkspaceScope } from "@/types/dashboard";

type WorkspacePickerProps = {
  organizations: OrganizationRecord[];
  apps: AppRecord[];
  organizationId: string;
  appId: string;
  onOrganizationChange: (value: string) => void;
  onAppChange: (value: string) => void;
};
type WorkspacePageProps = {
  title: string;
  description: string;
  scope?: ReturnType<typeof useWorkspaceScope>;
  children: ReactNode;
};
type PanelProps = { title: string; children: ReactNode; action?: ReactNode; tone?: "default" | "violet" };
type NoticeProps = { kind: "error" | "success" | "info"; children: ReactNode };
type DataTableProps = { headers: string[]; children: ReactNode };

export function useWorkspaceScope() {
  const [organizations, setOrganizations] = useState<OrganizationRecord[]>([]);
  const [apps, setApps] = useState<AppRecord[]>([]);
  const [organizationId, setOrganizationId] = useState("");
  const [appId, setAppId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let current = true;
    listOrganizations()
      .then((items) => {
        if (!current) return;
        setOrganizations(items);
        setOrganizationId((previous) => previous || items[0]?.id || "");
      })
      .catch(() => current && setError("Unable to load your organizations."))
      .finally(() => current && setLoading(false));
    return () => { current = false; };
  }, []);

  useEffect(() => {
    let current = true;
    if (!organizationId) return () => { current = false; };
    listApps(organizationId)
      .then((items) => {
        if (!current) return;
        setApps(items);
        setAppId((previous) => items.some((item) => item.id === previous) ? previous : items[0]?.id || "");
      })
      .catch(() => current && setError("Unable to load apps for this organization."));
    return () => { current = false; };
  }, [organizationId]);

  const scope = useMemo(
    () => organizationId && appId ? { organization_id: organizationId, app_id: appId } : null,
    [organizationId, appId],
  );
  const changeOrganization = (id: string) => {
    setAppId("");
    setOrganizationId(id);
  };

  return {
    organizations,
    apps,
    organizationId,
    appId,
    loading,
    error,
    setOrganizationId: changeOrganization,
    setAppId,
    setApps,
    scope,
  };
}

export function WorkspacePicker({
  organizations, apps, organizationId, appId, onOrganizationChange, onAppChange,
}: WorkspacePickerProps) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <label className="text-xs font-semibold uppercase tracking-wide text-white">
        Organization
        <select value={organizationId} onChange={(event) => onOrganizationChange(event.target.value)} className="mt-1.5 h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-normal normal-case text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100">
          {organizations.length === 0 && <option value="">No organizations</option>}
          {organizations.map((organization) => <option value={organization.id} key={organization.id}>{organization.name} · {organization.role}</option>)}
        </select>
      </label>
      <label className="text-xs font-semibold uppercase tracking-wide text-white">
        App
        <select value={appId} onChange={(event) => onAppChange(event.target.value)} disabled={!organizationId || apps.length === 0} className="mt-1.5 h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-normal normal-case text-slate-800 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100">
          {apps.length === 0 && <option value="">No apps in this organization</option>}
          {apps.map((app) => <option value={app.id} key={app.id}>{app.name}</option>)}
        </select>
      </label>
    </div>
  );
}

export function WorkspacePage({
  title, description, scope, children,
}: WorkspacePageProps) {
  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <header>
        <p className="text-sm font-semibold text-blue-700 dark:text-blue-300">ConnectDrive workspace</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950 dark:text-white sm:text-4xl">{title}</h1>
        <p className="mt-2 max-w-3xl text-base leading-7 text-slate-600 dark:text-slate-400">{description}</p>
      </header>
      {scope && <section className="rounded-xl border border-violet-800 bg-violet-700 p-4"><WorkspacePicker organizations={scope.organizations} apps={scope.apps} organizationId={scope.organizationId} appId={scope.appId} onOrganizationChange={scope.setOrganizationId} onAppChange={scope.setAppId} /></section>}
      {scope?.loading ? <div className="flex min-h-40 items-center justify-center" role="status"><LoaderCircle className="animate-spin text-blue-600" /><span className="sr-only">Loading workspace</span></div> : null}
      {scope?.error && <Notice kind="error">{scope.error}</Notice>}
      {!scope?.loading && scope && scope.organizations.length === 0 && <Notice kind="info">Create an organization before managing workspace resources. Go to <a href="/organization" className="font-semibold underline">Organization</a>.</Notice>}
      {!scope?.loading && scope && scope.organizations.length > 0 && scope.apps.length === 0 && <Notice kind="info">Create an app for this organization to start managing this area. Go to <a href="/apps" className="font-semibold underline">Apps</a>.</Notice>}
      {children}
    </div>
  );
}

export function Panel({ title, children, action, tone = "default" }: PanelProps) {
  const toneClass = tone === "violet" ? "border-violet-800 bg-violet-700 text-white" : "border-violet-700/20 bg-violet-600/20";
  const titleClass = tone === "violet" ? "text-white" : "text-slate-950 dark:text-white";
  return <section className={`rounded-2xl border p-5 shadow-sm sm:p-6 ${toneClass}`}><div className="mb-5 flex flex-wrap items-center justify-between gap-3"><h2 className={`text-lg font-semibold ${titleClass}`}>{title}</h2>{action}</div>{children}</section>;
}

export function Notice({ kind, children }: NoticeProps) {
  const style = kind === "error" ? "border-red-200 bg-red-50 text-red-800 dark:border-red-900 dark:bg-red-950/30 dark:text-red-200" : kind === "success" ? "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/30 dark:text-emerald-200" : "border-blue-200 bg-blue-50 text-blue-800 dark:border-blue-900 dark:bg-blue-950/30 dark:text-blue-200";
  return <div role={kind === "error" ? "alert" : "status"} className={`flex items-start gap-2 rounded-lg border p-3 text-sm ${style}`}>{kind === "error" && <AlertCircle size={17} className="mt-0.5 shrink-0" aria-hidden="true" />}<span>{children}</span></div>;
}

export const fieldClass = "h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100";
export const areaClass = "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100";
export const buttonClass = "inline-flex h-10 items-center justify-center rounded-lg bg-blue-700 px-4 text-sm font-semibold text-white transition hover:bg-blue-800 disabled:cursor-wait disabled:opacity-60";
export const secondaryButtonClass = "inline-flex h-9 items-center justify-center rounded-lg border border-blue-700 bg-blue-700 px-3 text-sm font-medium text-white transition hover:border-blue-800 hover:bg-blue-800 disabled:opacity-60";

export function DataTable({ headers, children }: DataTableProps) {
  return <div className="overflow-x-auto rounded-xl border border-violet-700/20"><table className="w-full min-w-[640px] text-left text-sm"><thead className="border-b border-violet-600 bg-violet-700 text-xs uppercase tracking-wide text-white"><tr>{headers.map((header) => <th key={header} className="px-3 py-3 font-semibold">{header}</th>)}</tr></thead><tbody className="divide-y divide-violet-700/15">{children}</tbody></table></div>;
}
