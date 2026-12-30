"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  ArrowDownToLine,
  BellRing,
  Check,
  ChevronDown,
  CircleCheck,
  Code2,
  Copy,
  Globe2,
  LockKeyhole,
  MousePointerClick,
  Send,
  ShieldCheck,
  Smartphone,
  Zap,
} from "lucide-react";
import { getVapidPublicKey } from "@/services/sdk-service";
import { Notice, WorkspacePicker, useWorkspaceScope } from "@/components/dashboard/workspace-common";

const useCases = [
  {
    icon: BellRing,
    title: "Product and service updates",
    text: "Let subscribers know when a release, status change, or important update is ready.",
  },
  {
    icon: MousePointerClick,
    title: "Bring visitors back",
    text: "Send a timely reminder that links people directly to useful content in your app or website.",
  },
  {
    icon: Globe2,
    title: "Content alerts",
    text: "Notify opted-in readers when new articles, offers, or announcements are published.",
  },
  {
    icon: Smartphone,
    title: "Browser-first reach",
    text: "Deliver concise messages through supported desktop and mobile browsers after permission is granted.",
  },
];

const setupSteps = [
  {
    number: "01",
    icon: Code2,
    title: "Register a service worker",
    text: "Serve a service worker from your site and register it in the browser. It receives push events and displays notifications.",
  },
  {
    number: "02",
    icon: ShieldCheck,
    title: "Ask for permission at the right moment",
    text: "Explain the value first, then request notification permission from a user action. Create the browser subscription with the VAPID public key below.",
  },
  {
    number: "03",
    icon: Send,
    title: "Register the subscription with ConnectDrive",
    text: "Send the subscription and the user's consent to the SDK registration endpoint using a public app API key.",
  },
];

function urlBase64ToUint8Array(value: string): ArrayBuffer {
  const padding = "=".repeat((4 - (value.length % 4)) % 4);
  const base64 = (value + padding)
    .replace(/-/g, "+")
    .replace(/_/g, "/");
  const raw = atob(base64);
  const output = new Uint8Array(raw.length);
  for (let index = 0; index < raw.length; index += 1) {
    output[index] = raw.charCodeAt(index);
  }
  return output.buffer;
}

function subscriptionUsesVapidKey(
  subscription: PushSubscription,
  vapidKey: string,
): boolean {
  const currentKey = subscription.options.applicationServerKey;
  if (!currentKey) return false;

  const currentBytes = new Uint8Array(currentKey);
  const expectedBytes = new Uint8Array(
    urlBase64ToUint8Array(vapidKey),
  );

  return (
    currentBytes.length === expectedBytes.length
    && currentBytes.every(
      (byte, index) => byte === expectedBytes[index],
    )
  );
}

function getOrCreateExternalId(): string {
  const storageKey = "connectdrive_web_push_external_id";
  const existing = window.localStorage.getItem(storageKey);
  if (existing) return existing;

  const externalId = `web-${globalThis.crypto.randomUUID()}`;
  window.localStorage.setItem(storageKey, externalId);
  return externalId;
}

function JourneyDiagram() {
  return (
    <div
      role="img"
      aria-label="A web push workflow: a website event starts a journey, checks subscriber consent, then sends a notification"
      className="relative min-h-[340px] overflow-hidden rounded-2xl border border-slate-200 bg-slate-50 p-5 dark:border-slate-700 dark:bg-slate-950 sm:p-8"
    >
      <div aria-hidden="true" className="absolute inset-x-5 top-5 flex items-center justify-between text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-400">
        <span>Automated journey</span>
        <span>Live workflow</span>
      </div>
      <div aria-hidden="true" className="absolute inset-0 flex flex-col items-center justify-center gap-4 px-5 py-16">
        <div className="flex w-full max-w-sm items-center gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-blue-600 text-sm font-bold text-white">1</span>
          <span className="flex-1 rounded-xl border border-blue-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 shadow-sm dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">Website event</span>
        </div>
        <ArrowRight size={19} className="rotate-90 text-blue-500" />
        <div className="flex w-full max-w-sm items-center gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-violet-600 text-sm font-bold text-white">2</span>
          <span className="flex-1 rounded-xl border border-violet-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 shadow-sm dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">Start journey</span>
        </div>
        <ArrowRight size={19} className="rotate-90 text-blue-500" />
        <div className="grid w-full max-w-sm grid-cols-[1fr_auto_1fr] items-center gap-2">
          <span className="rounded-xl border border-amber-200 bg-white px-3 py-3 text-center text-xs font-semibold text-slate-700 shadow-sm dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">Check consent</span>
          <ArrowRight size={18} className="text-blue-500" />
          <span className="rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-3 text-center text-xs font-semibold text-emerald-800 shadow-sm dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-300">Send web push</span>
        </div>
      </div>
    </div>
  );
}

export default function WebPush() {
  const workspace = useWorkspaceScope();
  const [vapidKey, setVapidKey] = useState("");
  const [keyError, setKeyError] = useState("");
  const [copyMessage, setCopyMessage] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [pushStatus, setPushStatus] = useState("");
  const [pushError, setPushError] = useState("");
  const [enablingPush, setEnablingPush] = useState(false);
  const [integrationCopied, setIntegrationCopied] = useState(false);
  const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "";
  const websiteSetupSnippet = `// Put this in a click handler on your website. Host service-worker.js at your website's root.
const vapidPublicKey = "${vapidKey || "YOUR_VAPID_PUBLIC_KEY"}";
const appApiKey = "YOUR_PUBLIC_APP_API_KEY";
const externalId = "YOUR_STABLE_USER_ID"; // Use your signed-in user's ID.

const permission = await Notification.requestPermission();
if (permission !== "granted") throw new Error("Notification permission was not granted.");

await navigator.serviceWorker.register("/service-worker.js");
const registration = await navigator.serviceWorker.ready;
const paddedKey = vapidPublicKey + "=".repeat((4 - vapidPublicKey.length % 4) % 4);
const applicationServerKey = Uint8Array.from(
  atob(paddedKey.replace(/-/g, "+").replace(/_/g, "/")),
  (character) => character.charCodeAt(0),
);
const subscription = await registration.pushManager.getSubscription()
  ?? await registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey });
const details = subscription.toJSON();

await fetch("${apiBaseUrl}/sdk/subscriptions/register", {
  method: "POST",
  headers: { "Content-Type": "application/json", "X-API-Key": appApiKey },
  body: JSON.stringify({
    external_id: externalId,
    consent_granted: true,
    subscription: { endpoint: details.endpoint, keys: details.keys },
  }),
});`;

  useEffect(() => {
    let current = true;
    getVapidPublicKey()
      .then(({ public_key }) => current && setVapidKey(public_key))
      .catch(() => current && setKeyError("The backend has not configured a Web Push VAPID public key yet."));
    return () => { current = false; };
  }, []);

  async function copyKey() {
    if (!vapidKey) return;
    try {
      await navigator.clipboard.writeText(vapidKey);
      setCopyMessage("VAPID public key copied.");
      window.setTimeout(() => setCopyMessage(""), 2500);
    } catch {
      setCopyMessage("Clipboard access is unavailable. Select and copy the key manually.");
    }
  }

  async function copyWebsiteSetup() {
    try {
      await navigator.clipboard.writeText(websiteSetupSnippet);
      setIntegrationCopied(true);
      window.setTimeout(() => setIntegrationCopied(false), 2500);
    } catch {
      setIntegrationCopied(false);
    }
  }

  async function enableWebPush() {
    setPushStatus("");
    setPushError("");

    if (!window.isSecureContext) {
      setPushError("Web Push requires HTTPS, or localhost during development.");
      return;
    }
    if (!("Notification" in window) || !("serviceWorker" in navigator)) {
      setPushError("This browser does not support Web Push.");
      return;
    }
    if (!("PushManager" in window)) {
      setPushError("This browser does not support push subscriptions.");
      return;
    }
    if (!vapidKey) {
      setPushError("The backend VAPID public key is not available.");
      return;
    }
    if (!apiKey.trim()) {
      setPushError("Enter the public API key for the app you want to configure.");
      return;
    }

    setEnablingPush(true);

    try {
      const permission = await Notification.requestPermission();
      if (permission === "denied") {
        throw new Error(`Notifications are blocked for ${window.location.origin}. Allow them in this site's browser settings, reload the page, and try again.`);
      }
      if (permission !== "granted") {
        throw new Error("The permission prompt was dismissed. Click Test Web Push in this browser again and choose Allow.");
      }

      const registration = await navigator.serviceWorker.register(
        "/service-worker.js",
        { scope: "/" },
      );
      await navigator.serviceWorker.ready;

      let subscription = await registration.pushManager.getSubscription();
      if (
        subscription
        && !subscriptionUsesVapidKey(subscription, vapidKey)
      ) {
        await subscription.unsubscribe();
        subscription = null;
      }

      if (!subscription) {
        subscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: urlBase64ToUint8Array(vapidKey),
        });
      }

      const subscriptionJson = subscription.toJSON();
      const keys = subscriptionJson.keys;
      if (
        !subscriptionJson.endpoint
        || !keys?.p256dh
        || !keys?.auth
      ) {
        throw new Error("The browser returned an incomplete push subscription.");
      }

      const response = await fetch(
        `${apiBaseUrl}/sdk/subscriptions/register`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-API-Key": apiKey.trim(),
          },
          body: JSON.stringify({
            external_id: getOrCreateExternalId(),
            consent_granted: true,
            subscription: {
              endpoint: subscriptionJson.endpoint,
              keys: {
                p256dh: keys.p256dh,
                auth: keys.auth,
              },
            },
          }),
        },
      );

      if (!response.ok) {
        const responseBody = await response.json().catch(() => null);
        const detail =
          typeof responseBody?.detail === "string"
            ? responseBody.detail
            : `Subscription registration failed (${response.status}).`;
        throw new Error(detail);
      }

      setPushStatus("Web Push is enabled for this browser.");
    } catch (error) {
      setPushError(
        error instanceof Error
          ? error.message
          : "Unable to enable Web Push.",
      );
    } finally {
      setEnablingPush(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8 pb-8">
      <section className="relative overflow-hidden rounded-3xl bg-slate-950 px-6 py-10 text-white shadow-xl sm:px-10 sm:py-14 lg:px-14">
        <div aria-hidden="true" className="pointer-events-none absolute -right-20 -top-28 size-80 rounded-full bg-blue-500/20 blur-3xl" />
        <div className="relative grid items-center gap-10 lg:grid-cols-[1.3fr_0.7fr]">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full border border-blue-300/25 bg-blue-400/10 px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.16em] text-blue-200">
              <Zap size={14} aria-hidden="true" /> ConnectDrive Web Push
            </p>
            <h1 className="mt-6 max-w-2xl text-4xl font-semibold tracking-tight sm:text-5xl lg:text-6xl">
              Reach subscribers, right in their browser.
            </h1>
            <p className="mt-5 max-w-2xl text-base leading-7 text-slate-300 sm:text-lg">
              Send timely updates to people who choose to hear from you. Web push can bring an audience back to your website or app without asking them to share an email address.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link href="/campaigns" className="inline-flex h-12 items-center justify-center gap-2 rounded-xl bg-blue-500 px-5 text-sm font-semibold text-white transition hover:bg-blue-400">
                Create a campaign <ArrowRight size={17} aria-hidden="true" />
              </Link>
              <Link href="/sdk" className="inline-flex h-12 items-center justify-center rounded-xl border border-violet-700 bg-violet-700 px-5 text-sm font-semibold text-white transition hover:border-violet-800 hover:bg-violet-800">
                Set up the SDK
              </Link>
            </div>
          </div>
          <div className="mx-auto flex w-full max-w-sm items-center justify-center">
            <div className="w-full rounded-2xl border border-white/15 bg-white/10 p-5 shadow-2xl backdrop-blur-sm">
              <div className="flex items-center gap-3">
                <span className="flex size-11 items-center justify-center rounded-xl bg-blue-500"><BellRing size={22} aria-hidden="true" /></span>
                <div><p className="text-sm font-semibold">Your next update</p><p className="mt-0.5 text-xs text-slate-300">A browser notification</p></div>
                <span className="ml-auto text-xs text-slate-400">now</span>
              </div>
              <div className="mt-5 rounded-xl bg-violet-600/20 p-4">
                <p className="text-sm font-semibold">A new update is ready</p>
                <p className="mt-1.5 text-xs leading-5 text-slate-300">Share a useful update with the people who have opted in to receive it.</p>
                <span className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-blue-300">Open ConnectDrive <ArrowRight size={13} /></span>
              </div>
              <div className="mt-4 flex items-center gap-2 text-xs text-slate-300"><CircleCheck size={15} className="text-emerald-300" /> Sent only to opted-in subscribers</div>
            </div>
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-violet-800 bg-violet-700 p-5 shadow-sm sm:p-6">
        <div className="mb-5">
          <h2 className="text-lg font-semibold text-white">Set up for an app</h2>
          <p className="mt-1 text-sm text-violet-100">Choose which ConnectDrive app you are configuring.</p>
        </div>
        {workspace.loading ? <p className="text-sm text-violet-100">Loading organizations and apps…</p> : workspace.organizations.length > 0 ? (
          <WorkspacePicker organizations={workspace.organizations} apps={workspace.apps} organizationId={workspace.organizationId} appId={workspace.appId} onOrganizationChange={workspace.setOrganizationId} onAppChange={workspace.setAppId} />
        ) : <Notice kind="info">Create an organization and app before configuring Web Push.</Notice>}
        {workspace.error && <div className="mt-4"><Notice kind="error">{workspace.error}</Notice></div>}
      </section>

      <section className="grid gap-6 lg:grid-cols-[1fr_1fr]">
        <article className="rounded-2xl border border-blue-700/20 bg-blue-600/20 p-5 shadow-sm sm:p-6">
          <div className="flex items-start gap-3">
            <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300"><LockKeyhole size={19} /></span>
            <div><h2 className="text-lg font-semibold text-slate-950 dark:text-white">Your VAPID public key</h2><p className="mt-1 text-sm leading-6 text-slate-600 dark:text-slate-400">Use this public key when creating subscriptions in your browser. Keep the matching private key on the backend.</p></div>
          </div>
          {keyError ? <div className="mt-5"><Notice kind="error">{keyError}</Notice></div> : <div className="mt-5">
            <div className="flex min-w-0 gap-2">
              <code className="min-h-11 min-w-0 flex-1 break-all rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300">{vapidKey || "Loading VAPID public key…"}</code>
              <button type="button" onClick={() => void copyKey()} disabled={!vapidKey} className="inline-flex h-11 shrink-0 items-center gap-2 rounded-lg border border-slate-300 bg-violet-700 px-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"><Copy size={15} />Copy</button>
            </div>
            {copyMessage && <p role="status" className="mt-2 text-xs text-slate-500">{copyMessage}</p>}
          </div>}
          <p className="mt-4 text-xs leading-5 text-slate-500">Browser subscriptions require a secure origin (HTTPS, or localhost during development) and user permission.</p>
          <div className="mt-5 border-t border-slate-200 pt-5 dark:border-slate-700">
            <label htmlFor="web-push-api-key" className="text-sm font-semibold text-slate-900 dark:text-slate-100">Public app API key</label>
            <p className="mt-1 text-xs leading-5 text-slate-500">This test subscribes the current ConnectDrive browser to the selected app. For customer websites, use the integration example below and keep the key in your site configuration.</p>
            <input
              id="web-push-api-key"
              type="text"
              autoComplete="off"
              value={apiKey}
              onChange={(event) => setApiKey(event.target.value)}
              placeholder="cd_pub_..."
              className="mt-3 h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
            />
            <button
              type="button"
              onClick={() => void enableWebPush()}
              disabled={!vapidKey || !apiKey.trim() || enablingPush}
              className="mt-3 inline-flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <BellRing size={16} />
              {enablingPush ? "Enabling Web Push…" : "Test Web Push in this browser"}
            </button>
            {pushStatus && <p role="status" className="mt-3 text-xs font-medium text-emerald-700 dark:text-emerald-300">{pushStatus}</p>}
            {pushError && <p role="alert" className="mt-3 text-xs font-medium text-red-700 dark:text-red-300">{pushError}</p>}
          </div>
        </article>

        <article className="rounded-2xl border border-violet-700/20 bg-violet-600/20 p-5 shadow-sm sm:p-6">
          <div className="flex items-start gap-3">
            <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-300"><Check size={19} /></span>
            <div><h2 className="text-lg font-semibold text-slate-950 dark:text-white">Three steps to get started</h2><p className="mt-1 text-sm leading-6 text-slate-600 dark:text-slate-400">Connect your website, ask for consent, then register each subscription.</p></div>
          </div>
          <ol className="mt-5 space-y-4">
            {setupSteps.map(({ number, icon: Icon, title, text }) => <li key={number} className="flex gap-3">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"><Icon size={17} /></span>
              <div><p className="text-sm font-semibold text-slate-900 dark:text-slate-100"><span className="mr-2 font-mono text-xs text-blue-600 dark:text-blue-300">{number}</span>{title}</p><p className="mt-1 text-xs leading-5 text-slate-500">{text}</p></div>
            </li>)}
          </ol>
          <Link href="/sdk" className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-blue-700 hover:text-blue-800 dark:text-blue-300">View SDK instructions <ArrowRight size={15} /></Link>
        </article>
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-8 lg:p-10">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="max-w-3xl">
            <p className="text-sm font-semibold text-blue-700 dark:text-blue-300">Customer website integration</p>
            <h2 className="mt-2 text-2xl font-semibold tracking-tight text-slate-950 dark:text-white">Install Web Push <span className="text-violet-700">on your own site</span></h2>
            <p className="mt-3 text-sm leading-6 text-slate-600 dark:text-slate-400">Browser subscriptions belong to the website origin that creates them. Copy the worker to your website&apos;s public root, then call the registration code from a permission button on that website. Use a stable ID from your own user account system.</p>
          </div>
          <a href="/service-worker.js" download="service-worker.js" className="inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-lg border border-violet-700 bg-violet-700 px-3 text-sm font-semibold text-white transition hover:border-violet-800 hover:bg-violet-800"><ArrowDownToLine size={16} />Download service worker</a>
        </div>
        <div className="mt-5 overflow-hidden rounded-xl border border-slate-200 dark:border-slate-700 bg-blue-700">
          <div className="flex items-center justify-between gap-3 bg-slate-50 px-4 py-2.5 dark:bg-slate-950">
            <p className="text-xs font-semibold  text-slate-600 dark:text-slate-300">Browser setup and ConnectDrive registration</p>
            <button type="button" onClick={() => void copyWebsiteSetup()} className="inline-flex items-center gap-1.5 rounded-md border border-blue-700 bg-blue-700 px-2.5 py-1.5 text-xs font-semibold text-white transition hover:border-blue-800 hover:bg-blue-800"><Copy size={13} />{integrationCopied ? "Copied" : "Copy code"}</button>
          </div>
          <pre className="max-h-[440px] overflow-auto whitespace-pre-wrap break-words bg-slate-950 p-4 text-xs leading-6 text-slate-100"><code>{websiteSetupSnippet}</code></pre>
        </div>
        <p className="mt-3 text-xs leading-5 text-slate-500">The VAPID key and public app key can be used in browser code. Never put the VAPID private key or a secret API key on the website.</p>
      </section>

      <section className="grid items-center gap-8 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-8 lg:grid-cols-[1fr_1.15fr] lg:p-10">
        <div>
          <p className="text-sm font-semibold text-blue-700 dark:text-blue-300">Fast setup and time to value</p>
          <h2 className="mt-2 text-2xl font-semibold tracking-tight text-slate-950 dark:text-white sm:text-3xl">Build a workflow, then send in minutes</h2>
          <p className="mt-4 text-sm leading-7 text-slate-600 dark:text-slate-400">Create dynamic messaging workflows with ConnectDrive&apos;s campaign tools and save time with automation. Our SDK handles the browser subscription details, so you can get set up and send your first web push notification without unnecessary onboarding delays.</p>
          <div className="mt-6 flex flex-col gap-3 sm:flex-row">
            <Link href="/campaigns" className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 text-sm font-semibold text-white transition hover:bg-blue-500">
              Build a campaign <ArrowRight size={16} />
            </Link>
            <Link href="/sdk" className="inline-flex h-11 items-center justify-center rounded-xl border border-violet-700 bg-violet-700 px-4 text-sm font-semibold text-white transition hover:border-violet-800 hover:bg-violet-800">
              Explore the SDK
            </Link>
          </div>
        </div>
        <JourneyDiagram />
      </section>

      <section>
        <div className="mb-5 max-w-2xl"><p className="text-sm font-semibold text-blue-700 dark:text-blue-300">Useful moments</p><h2 className="mt-2 text-2xl font-semibold tracking-tight text-slate-950 dark:text-white">Send a message when it matters</h2><p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-400">Web push works best when each notification is timely, relevant, and expected by the subscriber.</p></div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {useCases.map(({ icon: Icon, title, text }, index) => <article key={title} className={`rounded-2xl border p-5 ${index % 2 === 0 ? "border-blue-700/20 bg-blue-600/20" : "border-violet-700/20 bg-violet-600/20"}`}>
            <span className="flex size-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300"><Icon size={19} /></span>
            <h3 className="mt-4 text-base font-semibold text-slate-950 dark:text-white">{title}</h3>
            <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-400">{text}</p>
          </article>)}
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900 sm:p-6">
        <h2 className="text-xl font-semibold text-slate-950 dark:text-white">Web Push FAQs</h2>
        <div className="mt-4 divide-y divide-slate-200 dark:divide-slate-800">
          <details className="group py-4" open>
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-semibold text-slate-900 dark:text-slate-100">Should I use  web push notifications?<ChevronDown size={17} className="shrink-0 transition group-open:rotate-180" /></summary>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600 dark:text-slate-400">Web push can be useful when you have a clear, timely update for people who explicitly opted in. Use it alongside your other channels and let subscribers know what kinds of notifications to expect.</p>
          </details>
          <details className="group py-4" open>
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-semibold text-slate-900 dark:text-slate-100">What are the benefits of Web push notifications?<ChevronDown size={17} className="shrink-0 transition group-open:rotate-180" /></summary>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600 dark:text-slate-400">They appear through the browser after a visitor grants permission, which makes them useful for time-sensitive updates and links back to relevant pages. Results depend on your audience, message, and timing.</p>
          </details>
          <details className="group py-4" open>
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-semibold text-slate-900 dark:text-slate-100">How do web push notifications work?<ChevronDown size={17} className="shrink-0 transition group-open:rotate-180" /></summary>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600 dark:text-slate-400">A website registers a service worker, asks the visitor for notification permission, and creates a browser subscription using its VAPID public key. The site then registers that subscription with ConnectDrive. When a campaign is sent, the backend uses the stored subscription and VAPID private key to deliver the notification.</p>
          </details>
          <details className="group py-4" open>
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-semibold text-slate-900 dark:text-slate-100">Is web push notification software expensive?<ChevronDown size={17} className="shrink-0 transition group-open:rotate-180" /></summary>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600 dark:text-slate-400">Check your ConnectDrive plan and infrastructure configuration for usage limits. This project&apos;s Web Push setup uses your configured VAPID keys and backend push provider.</p>
          </details>
          <details className="group py-4" open>
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-semibold text-slate-900 dark:text-slate-100">What does a browser subscription contain?<ChevronDown size={17} className="shrink-0 transition group-open:rotate-180" /></summary>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600 dark:text-slate-400">The browser provides a push endpoint and encryption keys after the visitor grants permission. ConnectDrive stores the subscription for delivery; do not expose the private VAPID key in frontend code.</p>
          </details>
          <details className="group py-4">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-semibold text-slate-900 dark:text-slate-100">When should I ask the visitor for permission?<ChevronDown size={17} className="shrink-0 transition group-open:rotate-180" /></summary>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600 dark:text-slate-400">Ask after explaining what the visitor will receive, and preferably in response to an intentional action. Respect a declined choice and provide a way to manage notification preferences.</p>
          </details>
          <details className="group py-4 last:pb-0">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-semibold text-slate-900 dark:text-slate-100">Where do I register subscriptions?<ChevronDown size={17} className="shrink-0 transition group-open:rotate-180" /></summary>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600 dark:text-slate-400">Use <code className="rounded bg-slate-100 px-1.5 py-0.5 dark:bg-slate-800">{apiBaseUrl}/sdk/subscriptions/register</code> with an app API key, a stable external ID, the browser subscription, and explicit consent.</p>
          </details>
        </div>
      </section>
    </div>
  );
}
