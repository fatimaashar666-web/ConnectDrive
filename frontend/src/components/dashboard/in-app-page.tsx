"use client";

import Link from "next/link";
import { Code2, PanelsTopLeft } from "lucide-react";
import { Panel, WorkspacePage, useWorkspaceScope } from "@/components/dashboard/workspace-common";

const messageExamples = [
  { type: "banner", use: "A small notice at the top or bottom of a page." },
  { type: "modal", use: "A focused dialog for a welcome, offer, or prompt." },
  { type: "carousel", use: "A series of onboarding or feature slides." },
  { type: "announcement", use: "A product update or service announcement." },
  { type: "survey", use: "A question or feedback form shown in the app." },
];

export default function InAppPage() {
  const workspace = useWorkspaceScope();
  const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "";
  const sdkUrl = process.env.NEXT_PUBLIC_IN_APP_SDK_URL ?? "YOUR_CONNECTDRIVE_IN_APP_SDK_URL";
  const example = `<script src="${sdkUrl}" defer></script>
<script>
  window.addEventListener("DOMContentLoaded", function () {
    window.ConnectDriveInApp.init({
      apiBaseUrl: "${apiBaseUrl}",
      publicApiKey: "YOUR_PUBLIC_APP_API_KEY",
      externalId: "YOUR_STABLE_USER_ID"
    }).catch(console.error);
  });
</script>`;

  return (
    <WorkspacePage title="In-app messages" description="Publish targeted messages that your website or app fetches and renders for identified contacts." scope={workspace}>
      <Panel title="Create and publish a message">
        <ol className="list-inside list-decimal space-y-2 text-sm text-slate-700 dark:text-slate-300">
          <li>Create an active <Link className="font-semibold text-blue-700 underline dark:text-blue-300" href="/templates">in-app template</Link> with a content type and its fields.</li>
          <li>Create an <Link className="font-semibold text-blue-700 underline dark:text-blue-300" href="/campaigns">in-app campaign</Link> with that template and a dynamic segment.</li>
          <li>Choose <strong>Send now</strong> to publish it. Matching identified users receive it from the SDK endpoint while the campaign is running.</li>
          <li>Load the browser SDK in your customer-facing app and allow that website origin in backend CORS settings. The SDK renders messages and records impressions and clicks.</li>
        </ol>
      </Panel>

      <Panel title="Supported message types">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {messageExamples.map(({ type, use }, index) => <div key={type} className={`rounded-xl border p-4 ${index % 2 === 0 ? "border-blue-700/20 bg-blue-600/20" : "border-violet-700/20 bg-violet-600/20"}`}><h3 className="font-semibold capitalize">{type}</h3><p className="mt-1 text-sm text-slate-500">{use}</p></div>)}
        </div>
        <pre className="mt-4 overflow-x-auto rounded-xl bg-slate-950 p-4 text-xs text-slate-100">{JSON.stringify({ type: "banner", title: "Welcome", body: "See what is new.", button_label: "Explore", button_url: "/features" }, null, 2)}</pre>
      </Panel>

      <Panel title="Browser SDK setup">
        <div className="mb-3 flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300"><Code2 size={16} />Use a public app API key in the browser and a stable external ID after sign-in. Omit externalId for anonymous visitors.</div>
        <pre className="overflow-x-auto rounded-xl bg-slate-950 p-4 text-xs leading-5 text-slate-100">{example}</pre>
      </Panel>

      <Panel title="Campaign behavior">
        <div className="flex items-start gap-3 text-sm text-slate-600 dark:text-slate-300"><PanelsTopLeft size={18} className="mt-0.5 shrink-0 text-blue-600" /><p>In-app campaigns stay in the running state until you pause or complete them. The SDK returns only active templates and contacts matching the campaign segment. Impressions and clicks are stored as SDK events and appear in Events.</p></div>
      </Panel>
    </WorkspacePage>
  );
}
