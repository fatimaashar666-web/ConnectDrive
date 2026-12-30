"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Copy, KeyRound } from "lucide-react";
import axios from "axios";
import { createApiKey, deleteApiKey, getVapidPublicKey, listApiKeys, revokeApiKey } from "@/services/sdk-service";
import { areaClass, buttonClass, DataTable, fieldClass, Notice, Panel, secondaryButtonClass, WorkspacePage, useWorkspaceScope } from "@/components/dashboard/workspace-common";
import type { ApiKeyRecord, CreatedApiKey } from "@/types/dashboard";

type CodeBlockProps = { children: string };

export default function SdkPage() {
  const workspace = useWorkspaceScope(); const [keys, setKeys] = useState<ApiKeyRecord[]>([]); const [publicVapidKey, setPublicVapidKey] = useState("");
  const [keyName, setKeyName] = useState(""); const [keyType, setKeyType] = useState<"public" | "secret">("public"); const [createdKey, setCreatedKey] = useState<CreatedApiKey | null>(null);
  const [feedback, setFeedback] = useState(""); const [reload, setReload] = useState(0);
  useEffect(() => { let current = true; getVapidPublicKey().then((result) => current && setPublicVapidKey(result.public_key)).catch(() => current && setFeedback("The VAPID public key is not configured on the backend.")); return () => { current = false; }; }, []);
  useEffect(() => { let current = true; if (!workspace.organizationId || !workspace.appId) return () => { current = false; }; listApiKeys(workspace.appId, workspace.organizationId).then((data) => current && setKeys(data)).catch(() => current && setFeedback("Unable to load API keys. Check your app access.")); return () => { current = false; }; }, [workspace.organizationId, workspace.appId, reload]);
  async function create(event: FormEvent<HTMLFormElement>) { event.preventDefault(); if (!workspace.organizationId || !workspace.appId) return; try { const result = await createApiKey(workspace.appId, workspace.organizationId, { name: keyName.trim(), key_type: keyType }); setCreatedKey(result); setKeyName(""); setReload((v) => v + 1); } catch (error: unknown) { const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null; setFeedback(typeof detail === "string" ? detail : "Unable to create API key."); } }
  const baseUrl = process.env.NEXT_PUBLIC_API_URL ?? "";
  const inAppSdkUrl = process.env.NEXT_PUBLIC_IN_APP_SDK_URL ?? "YOUR_CONNECTDRIVE_IN_APP_SDK_URL";
  return <WorkspacePage title="SDK & API keys" description="Manage app API keys and use the backend’s SDK registration and event ingestion endpoints." scope={workspace}>
    {feedback && <Notice kind="error">{feedback}</Notice>}
    {createdKey && <Notice kind="success"><span className="block">API key created. Copy it now; the full value is shown only in this response.<code className="mt-2 block break-all rounded bg-emerald-100 p-2 font-mono dark:bg-emerald-900/50">{createdKey.api_key}</code><button className={`${secondaryButtonClass} mt-2`} onClick={() => void navigator.clipboard.writeText(createdKey.api_key)}><Copy size={14} className="mr-1" />Copy key</button><button className={`${secondaryButtonClass} ml-2 mt-2`} onClick={() => setCreatedKey(null)}>Hide key</button></span></Notice>}
    {workspace.scope && <Panel title="Create API key"><form onSubmit={create} className="grid gap-3 sm:grid-cols-[1fr_200px_auto]"><label className="text-sm font-medium">Key name<input className={fieldClass + " mt-1.5"} value={keyName} onChange={(e) => setKeyName(e.target.value)} maxLength={100} required /></label><label className="text-sm font-medium">Key type<select className={fieldClass + " mt-1.5"} value={keyType} onChange={(e) => setKeyType(e.target.value as "public" | "secret")}><option value="public">Public</option><option value="secret">Secret</option></select></label><button className={`${buttonClass} self-end`}><KeyRound size={15} className="mr-2" />Create key</button></form></Panel>}
    <Panel title="API keys">{keys.length ? <DataTable headers={["Name", "Prefix", "Type", "Status", "Last used", "Actions"]}>{keys.map((key) => <tr key={key.id}><td className="px-3 py-3 font-medium">{key.name}</td><td className="px-3 py-3 font-mono text-xs">{key.key_prefix}…</td><td className="px-3 py-3 capitalize">{key.key_type}</td><td className="px-3 py-3 capitalize">{key.status}</td><td className="px-3 py-3 text-slate-500">{key.last_used_at ? new Date(key.last_used_at).toLocaleString() : "Never"}</td><td className="px-3 py-3">{key.status === "active" ? <button className={secondaryButtonClass} onClick={async () => { if (!workspace.scope || !confirm(`Revoke API key “${key.name}”?`)) return; try { await revokeApiKey(workspace.appId, workspace.organizationId, key.id); setReload((v) => v + 1); } catch { setFeedback("Unable to revoke API key."); } }}>Revoke</button> : <button className={secondaryButtonClass} onClick={async () => { if (!workspace.scope || !confirm(`Permanently delete revoked API key “${key.name}”?`)) return; try { await deleteApiKey(workspace.appId, workspace.organizationId, key.id); setReload((v) => v + 1); } catch (error: unknown) { const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null; setFeedback(typeof detail === "string" ? detail : "Unable to delete API key."); } }}>Delete</button>}</td></tr>)}</DataTable> : <p className="text-sm text-slate-500">No API keys created for this app.</p>}</Panel>
    <Panel title="Web Push SDK registration"><p className="mb-3 text-sm text-slate-600 dark:text-slate-400">Use the public VAPID key in the browser when requesting a push subscription. Send the subscription to the SDK endpoint with an app API key and explicit user consent.</p><label className="text-sm font-medium">VAPID public key<input readOnly className={fieldClass + " mt-1.5 font-mono"} value={publicVapidKey} /></label><CodeBlock>{`POST ${baseUrl}/sdk/subscriptions/register\nX-API-Key: <app-api-key>\nContent-Type: application/json\n\n{\n  "external_id": "<stable-browser-user-id>",\n  "consent_granted": true,\n  "subscription": {\n    "endpoint": "<browser-subscription-endpoint>",\n    "keys": { "p256dh": "<key>", "auth": "<key>" }\n  }\n}`}</CodeBlock></Panel>
    <Panel title="Event ingestion"><p className="mb-3 text-sm text-slate-600 dark:text-slate-400">Send server or SDK events using an API key for this app.</p><CodeBlock>{`POST ${baseUrl}/events/ingest\nX-API-Key: <app-api-key>\nContent-Type: application/json\n\n{\n  "name": "purchase_completed",\n  "properties": { "order_id": "123" },\n  "source": "sdk"\n}`}</CodeBlock></Panel>
    <Panel title="In-app browser SDK"><p className="mb-3 text-sm text-slate-600 dark:text-slate-400">Serve the ConnectDrive browser SDK from a trusted HTTPS URL and allow your website origin in the backend CORS settings. Use the public key for this app in the browser. Pass a stable user ID after login; omit externalId for an anonymous browser visitor.</p><CodeBlock>{`<script src="${inAppSdkUrl}" defer></script>
<script>
  window.addEventListener("DOMContentLoaded", function () {
    window.ConnectDriveInApp.init({
      apiBaseUrl: "${baseUrl}",
      publicApiKey: "<public-app-api-key>",
      externalId: "<stable-user-id>"
    }).catch(console.error);
  });
</script>`}</CodeBlock><p className="mt-3 text-xs text-slate-500">For anonymous visitors, remove the externalId property. The SDK creates and reuses an anonymous browser ID. Messages are shown once per browser tab session.</p></Panel>
  </WorkspacePage>;
}

function CodeBlock({ children }: CodeBlockProps) { return <pre className={`${areaClass} mt-3 overflow-x-auto whitespace-pre-wrap break-words bg-slate-950 p-4 font-mono text-xs text-slate-100`}>{children}</pre>; }
