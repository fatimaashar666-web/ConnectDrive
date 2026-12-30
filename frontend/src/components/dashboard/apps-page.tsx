"use client";

import { useEffect, useState, type FormEvent } from "react";
import axios from "axios";
import { createApp, listApps, updateApp, updateAppStatus } from "@/services/apps-service";
import { buttonClass, DataTable, fieldClass, Notice, Panel, secondaryButtonClass, WorkspacePage, useWorkspaceScope } from "@/components/dashboard/workspace-common";
import type { AppRecord } from "@/types/dashboard";

export default function AppsPage() {
  const workspace = useWorkspaceScope();
  const [items, setItems] = useState<AppRecord[]>([]);
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [description, setDescription] = useState("");
  const [editing, setEditing] = useState<AppRecord | null>(null);
  const [feedback, setFeedback] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let current = true;
    if (!workspace.organizationId) return () => { current = false; };
    listApps(workspace.organizationId)
      .then((data) => current && setItems(data))
      .catch(() => current && setFeedback("Unable to load apps."));
    return () => { current = false; };
  }, [workspace.organizationId, reload]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace.organizationId) return;
    setIsSaving(true); setFeedback("");
    try {
      if (editing) {
        await updateApp(editing.id, workspace.organizationId, { name, slug, description: description || null });
      } else {
        const created = await createApp({ organization_id: workspace.organizationId, name, slug, description: description || null });
        workspace.setApps((existing) => [...existing, created]);
        workspace.setAppId(created.id);
      }
      setName(""); setSlug(""); setDescription(""); setEditing(null); setReload((value) => value + 1);
    } catch (error: unknown) {
      const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null;
      setFeedback(typeof detail === "string" ? detail : "Unable to save this app. Check the values and try again.");
    } finally { setIsSaving(false); }
  }

  function editApp(app: AppRecord) { setEditing(app); setName(app.name); setSlug(app.slug); setDescription(app.description ?? ""); }

  return (
    <WorkspacePage title="Apps" description="Create and manage applications connected to your organization." scope={workspace}>
      {feedback && <Notice kind="error">{feedback}</Notice>}
      {workspace.organizationId && <Panel title={editing ? "Update app" : "Create app"}>
        <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm font-medium">Name<input className={fieldClass + " mt-1.5"} value={name} onChange={(e) => setName(e.target.value)} maxLength={150} required /></label>
          <label className="text-sm font-medium">Slug<input className={fieldClass + " mt-1.5"} value={slug} onChange={(e) => setSlug(e.target.value)} maxLength={100} pattern="[A-Za-z0-9-]+" required /></label>
          <label className="text-sm font-medium sm:col-span-2">Description<textarea className="mt-1.5 min-h-20 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950" value={description} onChange={(e) => setDescription(e.target.value)} /></label>
          <div className="flex gap-2 sm:col-span-2"><button className={buttonClass} disabled={isSaving}>{isSaving ? "Saving..." : editing ? "Save changes" : "Create app"}</button>{editing && <button type="button" className={secondaryButtonClass} onClick={() => { setEditing(null); setName(""); setSlug(""); setDescription(""); }}>Cancel</button>}</div>
        </form>
      </Panel>}
      <Panel title="Your apps">
        {items.length === 0 ? <p className="text-sm text-slate-500">No apps in this organization yet.</p> : <DataTable headers={["App", "Slug", "Status", "Created", "Actions"]}>{items.map((app) => <tr key={app.id}><td className="px-3 py-3 font-medium">{app.name}<div className="text-xs text-slate-500">{app.description}</div></td><td className="px-3 py-3">{app.slug}</td><td className="px-3 py-3"><select aria-label={`Status for ${app.name}`} value={app.status} onChange={async (e) => { try { await updateAppStatus(app.id, app.organization_id, e.target.value as "active" | "paused" | "archived"); setReload((v) => v + 1); } catch { setFeedback("Unable to update app status."); } }} className="rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-700 dark:bg-slate-950">{["active", "paused", "archived"].map((status) => <option key={status}>{status}</option>)}</select></td><td className="px-3 py-3 text-slate-500">{new Date(app.created_at).toLocaleDateString()}</td><td className="px-3 py-3"><button type="button" className={secondaryButtonClass} onClick={() => editApp(app)}>Edit</button></td></tr>)}</DataTable>}
      </Panel>
    </WorkspacePage>
  );
}
