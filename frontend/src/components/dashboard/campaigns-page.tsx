"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import axios from "axios";
import {
  createCampaign,
  createCampaignRecipients,
  createCampaignRun,
  deleteCampaign,
  listCampaignRunRecipients,
  listCampaigns,
  processCampaignRun,
  updateCampaign,
} from "@/services/campaigns-service";
import { listSegments } from "@/services/segments-service";
import { listTemplates } from "@/services/templates-service";
import {
  buttonClass,
  DataTable,
  fieldClass,
  Notice,
  Panel,
  secondaryButtonClass,
  WorkspacePage,
  useWorkspaceScope,
} from "@/components/dashboard/workspace-common";
import type { CampaignRecord, Channel, SegmentRecord, TemplateRecord } from "@/types/dashboard";

type CampaignTargets = { templateId: string; segmentId: string };

function toLocalDateTime(value: string | null) {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
}

function errorMessage(error: unknown, fallback: string) {
  const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null;
  return typeof detail === "string" ? detail : fallback;
}

export default function CampaignsPage() {
  const workspace = useWorkspaceScope();
  const [items, setItems] = useState<CampaignRecord[]>([]);
  const [templates, setTemplates] = useState<TemplateRecord[]>([]);
  const [segments, setSegments] = useState<SegmentRecord[]>([]);
  const [targetDrafts, setTargetDrafts] = useState<Record<string, CampaignTargets>>({});
  const [name, setName] = useState("");
  const [channel, setChannel] = useState<Channel>("push");
  const [description, setDescription] = useState("");
  const [templateId, setTemplateId] = useState("");
  const [segmentId, setSegmentId] = useState("");
  const [scheduledAt, setScheduledAt] = useState("");
  const [scheduleDrafts, setScheduleDrafts] = useState<Record<string, string>>({});
  const [feedback, setFeedback] = useState("");
  const [busyCampaignId, setBusyCampaignId] = useState("");
  const [savingTargetsId, setSavingTargetsId] = useState("");
  const [savingScheduleId, setSavingScheduleId] = useState("");
  const [reload, setReload] = useState(0);
  const eligibleTemplates = templates.filter((template) => template.channel === channel && template.status === "active");
  const activeSegments = segments.filter((segment) => segment.status === "active");

  useEffect(() => {
    let current = true;
    if (!workspace.scope) return () => { current = false; };
    Promise.all([
      listCampaigns(workspace.scope),
      listTemplates(workspace.scope),
      listSegments(workspace.scope),
    ])
      .then(([campaignData, templateData, segmentData]) => {
        if (!current) return;
        setItems(campaignData);
        setTemplates(templateData);
        setSegments(segmentData);
        setScheduleDrafts(Object.fromEntries(campaignData.map((campaign) => [campaign.id, toLocalDateTime(campaign.scheduled_at)])));
        setTargetDrafts(Object.fromEntries(campaignData.map((campaign) => [campaign.id, {
          templateId: campaign.template_id ?? "",
          segmentId: campaign.segment_id ?? "",
        }])));
      })
      .catch(() => current && setFeedback("Unable to load campaigns, templates, or segments."));
    return () => { current = false; };
  }, [workspace.scope, reload]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace.scope) return;
    setFeedback("");
    const scheduledDate = scheduledAt ? new Date(scheduledAt) : null;
    if (scheduledDate && scheduledDate <= new Date()) {
      setFeedback("Choose a schedule time in the future.");
      return;
    }
    try {
      await createCampaign(workspace.scope, {
        name: name.trim(),
        channel,
        description: description.trim() || null,
        template_id: templateId,
        segment_id: segmentId,
        scheduled_at: scheduledDate?.toISOString() ?? null,
      });
      setName("");
      setDescription("");
      setTemplateId("");
      setSegmentId("");
      setScheduledAt("");
      setReload((value) => value + 1);
      setFeedback("Campaign created with its template and target segment.");
    } catch (error: unknown) {
      setFeedback(errorMessage(error, "Unable to create campaign. Check your app permissions and try again."));
    }
  }

  async function saveTargets(campaign: CampaignRecord) {
    if (!workspace.scope) return;
    const targets = targetDrafts[campaign.id];
    if (!targets?.templateId || !targets.segmentId) {
      setFeedback("Select both an active, matching template and an active segment.");
      return;
    }
    setSavingTargetsId(campaign.id);
    setFeedback("");
    try {
      const updated = await updateCampaign(campaign.id, workspace.scope, { template_id: targets.templateId, segment_id: targets.segmentId });
      setItems((current) => current.map((item) => item.id === updated.id ? updated : item));
      setTargetDrafts((current) => ({
        ...current,
        [updated.id]: { templateId: updated.template_id ?? "", segmentId: updated.segment_id ?? "" },
      }));
      setFeedback(`Targets saved for ${campaign.name}.`);
    } catch (error: unknown) {
      setFeedback(errorMessage(error, "Unable to save campaign targets."));
    } finally {
      setSavingTargetsId("");
    }
  }

  async function changeStatus(campaign: CampaignRecord, nextStatus: string, select: HTMLSelectElement) {
    if (nextStatus === "scheduled" && (!campaign.scheduled_at || new Date(campaign.scheduled_at) <= new Date())) {
      setFeedback("To schedule this campaign, save a future schedule time first.");
      select.value = campaign.status;
      return;
    }
    try {
      setFeedback("");
      await updateCampaign(campaign.id, workspace.scope!, { status: nextStatus });
      setReload((value) => value + 1);
    } catch (error: unknown) {
      setFeedback(errorMessage(error, "Unable to update campaign status."));
      select.value = campaign.status;
    }
  }

  async function sendCampaign(campaign: CampaignRecord) {
    if (!workspace.scope) return;
    if (campaign.channel !== "push" && campaign.channel !== "email" && campaign.channel !== "sms" && campaign.channel !== "in_app") {
      setFeedback("Campaign delivery currently supports email, SMS, push, and in-app channels.");
      return;
    }
    if (!campaign.template_id || !campaign.segment_id) {
      setFeedback("Choose and save an active template and target segment before starting this campaign.");
      return;
    }
    if (campaign.scheduled_at && new Date(campaign.scheduled_at) > new Date()) {
      setFeedback("This campaign has a future schedule. Change or clear its schedule before sending it now.");
      return;
    }
    if (!window.confirm(`Start sending “${campaign.name}” to the contacts matching its segment?`)) return;

    setBusyCampaignId(campaign.id);
    setFeedback("Starting the campaign run…");
    try {
      await updateCampaign(campaign.id, workspace.scope, { status: "running", scheduled_at: null });
      if (campaign.channel === "in_app") {
        setFeedback(`In-app campaign “${campaign.name}” is live. Identified users matching its segment can now receive it through the SDK.`);
        setReload((value) => value + 1);
        return;
      }
      const run = await createCampaignRun(campaign.id, workspace.scope);
      const prepared = await createCampaignRecipients(run.id, workspace.scope);
      if (prepared.created_recipients === 0) {
        setFeedback(`The campaign run started, but no eligible contacts matched. Check the segment and confirm contacts have a verified ${campaign.channel === "email" ? "email" : campaign.channel === "sms" ? "phone number and SMS consent" : "Web Push subscription"}.`);
        setReload((value) => value + 1);
        return;
      }

      let sent = 0;
      let failed = 0;
      let skipped = 0;
      let remaining = prepared.created_recipients;
      let due = remaining;
      for (let batch = 0; batch < 100 && due > 0; batch += 1) {
        const result = await processCampaignRun(run.id, workspace.scope, 25);
        sent = result.sent;
        failed = result.failed;
        skipped = result.skipped;
        remaining = result.remaining_pending;
        due = result.due_pending;
        if (result.processed_in_batch === 0) break;
      }
      setFeedback(remaining > 0 && due === 0
        ? `Run processed: ${sent} sent, ${failed} failed, ${skipped} skipped. ${remaining} recipient(s) remain pending for a later retry.`
        : `Run finished: ${sent} sent, ${failed} failed, ${skipped} skipped.`);
      if (failed > 0) {
        const recipients = await listCampaignRunRecipients(run.id, workspace.scope);
        const reason = recipients.find((recipient) => recipient.status === "failed" && recipient.error_message)?.error_message;
        if (reason) setFeedback((message) => `${message} First delivery error: ${reason}`);
      }
      setReload((value) => value + 1);
    } catch (error: unknown) {
      setFeedback(errorMessage(error, "The campaign run could not be completed. Check the template, segment, app subscriptions, and Web Push settings."));
      setReload((value) => value + 1);
    } finally {
      setBusyCampaignId("");
    }
  }

  async function removeCampaign(campaign: CampaignRecord) {
    if (!workspace.scope || !window.confirm(`Delete campaign “${campaign.name}”?`)) return;
    try {
      await deleteCampaign(campaign.id, workspace.scope);
      setReload((value) => value + 1);
    } catch {
      setFeedback("Unable to delete campaign.");
    }
  }

  async function saveSchedule(campaign: CampaignRecord) {
    if (!workspace.scope) return;
    const value = scheduleDrafts[campaign.id] || "";
    const date = value ? new Date(value) : null;
    if (!date && campaign.status === "scheduled") {
      setFeedback("Change the campaign status before clearing its scheduled time.");
      return;
    }
    if (date && date <= new Date()) {
      setFeedback("Choose a schedule time in the future.");
      return;
    }
    setSavingScheduleId(campaign.id);
    setFeedback("");
    try {
      const updated = await updateCampaign(campaign.id, workspace.scope, { scheduled_at: date?.toISOString() ?? null });
      setItems((current) => current.map((item) => item.id === updated.id ? updated : item));
      setScheduleDrafts((current) => ({ ...current, [updated.id]: toLocalDateTime(updated.scheduled_at) }));
      setFeedback(`Schedule saved for ${campaign.name}.`);
    } catch (error: unknown) {
      setFeedback(errorMessage(error, "Unable to update the campaign schedule."));
    } finally {
      setSavingScheduleId("");
    }
  }

  return (
    <WorkspacePage title="Campaigns" description="Create, configure, and send campaigns to eligible contacts for the selected app." scope={workspace}>
      {feedback && <Notice kind={feedback.includes("Targets saved") || feedback.includes("Schedule saved") ? "success" : feedback.startsWith("Unable") || feedback.includes("could not") || feedback.includes("couldn’t") || feedback.includes("failed") || feedback.includes("error:") ? "error" : "info"}>{feedback}</Notice>}
      {workspace.scope && <Panel title="Create campaign">
        <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm font-medium">Campaign name<input className={`${fieldClass} mt-1.5`} value={name} onChange={(event) => setName(event.target.value)} maxLength={150} required /></label>
          <label className="text-sm font-medium">Channel<select className={`${fieldClass} mt-1.5`} value={channel} onChange={(event) => { setChannel(event.target.value as Channel); setTemplateId(""); }}>
            {["email", "push", "sms", "in_app"].map((item) => <option key={item} value={item}>{item === "push" ? "Web Push" : item.replace("_", " ")}</option>)}
          </select></label>
          <label className="text-sm font-medium">Active {channel} template<select className={`${fieldClass} mt-1.5`} value={templateId} onChange={(event) => setTemplateId(event.target.value)} required>
            <option value="">Choose a template</option>{eligibleTemplates.map((template) => <option key={template.id} value={template.id}>{template.name}</option>)}
          </select></label>
          <label className="text-sm font-medium">Target segment<select className={`${fieldClass} mt-1.5`} value={segmentId} onChange={(event) => setSegmentId(event.target.value)} required>
            <option value="">Choose a segment</option>{activeSegments.map((segment) => <option key={segment.id} value={segment.id}>{segment.name}</option>)}
          </select></label>
          <label className="text-sm font-medium">Schedule (optional)<input type="datetime-local" className={`${fieldClass} mt-1.5`} value={scheduledAt} onChange={(event) => setScheduledAt(event.target.value)} /></label>
          <label className="text-sm font-medium sm:col-span-2">Description<textarea className="mt-1.5 min-h-20 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950" value={description} onChange={(event) => setDescription(event.target.value)} maxLength={500} /></label>
          <div className="sm:col-span-2"><button className={buttonClass}>Create campaign</button>
            <p className="mt-2 text-xs text-slate-500">Campaigns start as drafts. You can start a run after creating the campaign. Templates must be active and match the selected channel.</p>
            {(eligibleTemplates.length === 0 || activeSegments.length === 0) && <p className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs"><Link className="font-semibold text-blue-700 underline dark:text-blue-300" href="/templates">Create or activate a matching template</Link><Link className="font-semibold text-blue-700 underline dark:text-blue-300" href="/segments">Create a target segment</Link></p>}
          </div>
        </form>
      </Panel>}
      <Panel title="Campaign list">
        {items.length === 0 ? <p className="text-sm text-slate-500">No campaigns for this app yet.</p> : <DataTable headers={["Campaign", "Channel", "Template", "Segment", "Status", "Schedule", "Actions"]}>
          {items.map((campaign) => {
            const targets = targetDrafts[campaign.id] ?? { templateId: campaign.template_id ?? "", segmentId: campaign.segment_id ?? "" };
            const matchingTemplates = templates.filter((template) => template.channel === campaign.channel && template.status === "active");
            const hasTargets = Boolean(campaign.template_id && campaign.segment_id);
            return <tr key={campaign.id}>
              <td className="px-3 py-3 font-medium">{campaign.name}<div className="text-xs font-normal text-slate-500">{campaign.description}</div></td>
              <td className="px-3 py-3 capitalize">{campaign.channel === "push" ? "Web Push" : campaign.channel.replace("_", " ")}</td>
              <td className="px-3 py-3"><select aria-label={`Template for ${campaign.name}`} className={`${fieldClass} min-w-40`} value={targets.templateId} onChange={(event) => setTargetDrafts((drafts) => ({ ...drafts, [campaign.id]: { ...targets, templateId: event.target.value } }))}>
                <option value="">Choose template</option>{matchingTemplates.map((template) => <option key={template.id} value={template.id}>{template.name}</option>)}
              </select></td>
              <td className="px-3 py-3"><select aria-label={`Segment for ${campaign.name}`} className={`${fieldClass} min-w-40`} value={targets.segmentId} onChange={(event) => setTargetDrafts((drafts) => ({ ...drafts, [campaign.id]: { ...targets, segmentId: event.target.value } }))}>
                <option value="">Choose segment</option>{activeSegments.map((segment) => <option key={segment.id} value={segment.id}>{segment.name}</option>)}
              </select><button type="button" disabled={savingTargetsId === campaign.id} className={`${secondaryButtonClass} mt-2`} onClick={() => void saveTargets(campaign)}>{savingTargetsId === campaign.id ? "Saving…" : "Save targets"}</button></td>
              <td className="px-3 py-3"><select value={campaign.status} aria-label={`Status for ${campaign.name}`} onChange={(event) => void changeStatus(campaign, event.target.value, event.currentTarget)} className="rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-700 dark:bg-slate-950">
                {["draft", "scheduled", "running", "paused", "completed", "cancelled", "failed"].map((status) => <option key={status}>{status}</option>)}
              </select></td>
              <td className="px-3 py-3"><div className="flex min-w-64 items-center gap-2"><input aria-label={`Schedule time for ${campaign.name}`} type="datetime-local" className="h-9 min-w-0 rounded border border-slate-300 bg-white px-2 text-xs dark:border-slate-700 dark:bg-slate-950" value={scheduleDrafts[campaign.id] ?? ""} onChange={(event) => setScheduleDrafts((drafts) => ({ ...drafts, [campaign.id]: event.target.value }))} /><button type="button" disabled={savingScheduleId === campaign.id} className={secondaryButtonClass} onClick={() => void saveSchedule(campaign)}>{savingScheduleId === campaign.id ? "Saving…" : "Save"}</button></div></td>
              <td className="px-3 py-3"><div className="flex flex-col items-start gap-2">
                <button type="button" disabled={!hasTargets || busyCampaignId === campaign.id} title={!hasTargets ? "Choose and save an active template and segment first." : undefined} className={buttonClass} onClick={() => void sendCampaign(campaign)}>{busyCampaignId === campaign.id ? "Sending…" : "Send now"}</button>
                {!hasTargets && <span className="max-w-48 text-xs text-slate-500">Save an active template and segment to enable sending.</span>}
                <button type="button" disabled={busyCampaignId === campaign.id} className={secondaryButtonClass} onClick={() => void removeCampaign(campaign)}>Delete</button>
              </div></td>
            </tr>;
          })}
        </DataTable>}
      </Panel>
    </WorkspacePage>
  );
}
