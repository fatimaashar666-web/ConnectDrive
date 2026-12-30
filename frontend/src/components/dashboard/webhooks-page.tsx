import { ExternalLink, Webhook } from "lucide-react";
import { getResendWebhookIntegration } from "@/services/webhook-service";
import { Notice, Panel, WorkspacePage } from "@/components/dashboard/workspace-common";

export default function WebhooksPage() {
  const integration = getResendWebhookIntegration();
  return <WorkspacePage title="Webhooks" description="Webhook endpoints currently implemented by the ConnectDrive backend." >
    <Notice kind="info">The current backend has an inbound Resend email-provider webhook. It does not yet expose endpoints to create or manage customer webhook subscriptions.</Notice>
    <Panel title="Resend email events"><p className="text-sm leading-6 text-slate-600 dark:text-slate-400">Configure this endpoint in Resend to deliver signed email events to ConnectDrive. The backend validates the Svix signature using <code>{integration.configuredByEnvironment}</code>.</p><label className="mt-4 block text-sm font-medium">Webhook URL<code className="mt-1.5 block break-all rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-sm dark:border-slate-700 dark:bg-slate-950">{integration.endpoint}</code></label><p className="mt-4 flex items-center gap-2 text-sm text-slate-600 dark:text-slate-400"><Webhook size={16} aria-hidden="true" />Method: {integration.method} · Signed JSON payload · Provider: {integration.provider}</p><a href="https://resend.com/webhooks" target="_blank" rel="noreferrer" className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-blue-700 hover:underline dark:text-blue-300">Resend webhook documentation <ExternalLink size={14} aria-hidden="true" /></a></Panel>
  </WorkspacePage>;
}
