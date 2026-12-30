"use client";

import { useEffect, useMemo, useState, type FormEvent } from "react";
import axios from "axios";
import { createEvent, getEventAnalytics, listEvents } from "@/services/events-service";
import { listCampaigns } from "@/services/campaigns-service";
import { listContacts } from "@/services/contacts-service";
import { areaClass, buttonClass, DataTable, fieldClass, Notice, Panel, WorkspacePage, useWorkspaceScope } from "@/components/dashboard/workspace-common";
import type { CampaignRecord, ContactRecord, EventAnalytics, EventRecord } from "@/types/dashboard";

type MetricProps = { label: string; value: number };

export default function EventsPage() {
  const workspace = useWorkspaceScope(); const [events, setEvents] = useState<EventRecord[]>([]); const [analytics, setAnalytics] = useState<EventAnalytics | null>(null); const [campaigns, setCampaigns] = useState<CampaignRecord[]>([]); const [contacts, setContacts] = useState<ContactRecord[]>([]);
  const [name, setName] = useState(""); const [properties, setProperties] = useState("{}"); const [contactId, setContactId] = useState(""); const [feedback, setFeedback] = useState(""); const [reload, setReload] = useState(0);
  const campaignNames = useMemo(() => new Map(campaigns.map((campaign) => [campaign.id, campaign.name])), [campaigns]);
  useEffect(() => { let current = true; if (!workspace.scope) return () => { current = false; }; Promise.all([listEvents({ ...workspace.scope, limit: 50, offset: 0 }), getEventAnalytics(workspace.scope), listCampaigns(workspace.scope).catch(() => []), listContacts({ ...workspace.scope, limit: 100, offset: 0, status: "active" }).catch(() => [])]).then(([list, summary, campaignList, contactList]) => { if (current) { setEvents(list); setAnalytics(summary); setCampaigns(campaignList); setContacts(contactList); } }).catch(() => current && setFeedback("Unable to load event data.")); return () => { current = false; }; }, [workspace.scope, reload]);
  async function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); if (!workspace.scope) return; let parsed: Record<string, unknown>; try { parsed = JSON.parse(properties) as Record<string, unknown>; if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error(); } catch { setFeedback("Event properties must be a JSON object."); return; } try { await createEvent(workspace.scope, { name, properties: parsed, source: "api", ...(contactId.trim() ? { contact_id: contactId.trim() } : {}) }); setName(""); setContactId(""); setProperties("{}"); setFeedback("Event recorded."); setReload((v) => v + 1); } catch (error: unknown) { const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null; setFeedback(typeof detail === "string" ? detail : "Unable to record event."); } }
  return <WorkspacePage title="Events" description="Review events received by an app, check aggregate counts, and record a test or administrative event." scope={workspace}>
    {feedback && <Notice kind={feedback.includes("Unable") || feedback.includes("must") ? "error" : "success"}>{feedback}</Notice>}
    {analytics && <div className="grid gap-3 sm:grid-cols-3"><Metric label="Total events" value={analytics.total_events} /><Metric label="Event names" value={analytics.unique_event_names} /><Metric label="Contacts with events" value={analytics.unique_contacts} /></div>}
    {workspace.scope && <Panel title="Record event"><form onSubmit={submit} className="grid gap-3 sm:grid-cols-2"><label className="text-sm font-medium">Event name<input className={fieldClass + " mt-1.5"} value={name} onChange={(e) => setName(e.target.value)} maxLength={150} required /></label><label className="text-sm font-medium">Contact (optional)<select className={fieldClass + " mt-1.5"} value={contactId} onChange={(e) => setContactId(e.target.value)}><option value="">No contact</option>{contacts.map((contact) => <option key={contact.id} value={contact.id}>{contact.full_name || [contact.first_name, contact.last_name].filter(Boolean).join(" ") || contact.external_id || `Contact ${contact.id.slice(0, 8)}`}</option>)}</select></label><label className="text-sm font-medium sm:col-span-2">Properties JSON<textarea className={`${areaClass} mt-1.5 min-h-24 font-mono`} value={properties} onChange={(e) => setProperties(e.target.value)} /></label><div className="sm:col-span-2"><button className={buttonClass}>Record event</button><p className="mt-2 text-xs text-slate-500">Events recorded here use the authenticated API and source “api”. SDK ingestion uses the app API key.</p></div></form></Panel>}
    {analytics && <Panel title="Events by name">{analytics.event_counts.length ? <DataTable headers={["Event", "Count"]}>{analytics.event_counts.map((item) => <tr key={item.name}><td className="px-3 py-3 font-medium">{item.name}</td><td className="px-3 py-3">{item.count}</td></tr>)}</DataTable> : <p className="text-sm text-slate-500">No event activity yet.</p>}</Panel>}
    <Panel title="Recent events">{events.length ? <DataTable headers={["Name", "Source", "Contact", "Occurred", "Campaign"]}>{events.map((item) => <tr key={item.id}><td className="px-3 py-3 font-medium">{item.name}</td><td className="px-3 py-3 capitalize">{item.source}</td><td className="px-3 py-3">{item.contact_full_name || "—"}</td><td className="px-3 py-3 text-slate-500">{new Date(item.occurred_at).toLocaleString()}</td><td className="px-3 py-3">{getCampaignName(item.properties, campaignNames)}</td></tr>)}</DataTable> : <p className="text-sm text-slate-500">No events found for this app.</p>}</Panel>
  </WorkspacePage>;
}

function Metric({ label, value }: MetricProps) { return <div className="rounded-xl border border-violet-700/20 bg-violet-600/20 p-4"><p className="text-sm text-slate-500">{label}</p><p className="mt-2 text-2xl font-semibold text-slate-950 dark:text-white">{value.toLocaleString()}</p></div>; }

function getCampaignName(properties: Record<string, unknown>, campaignNames: Map<string, string>) {
  const campaignId = properties.campaign_id;
  return typeof campaignId === "string" ? campaignNames.get(campaignId) ?? "—" : "—";
}
