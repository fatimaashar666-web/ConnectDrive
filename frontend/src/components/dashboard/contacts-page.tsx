"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Archive, Download, Pencil, Upload } from "lucide-react";
import axios from "axios";
import { archiveContact, countContacts, createContact, exportContacts, importContacts, listContacts, updateContact } from "@/services/contacts-service";
import { createContactIdentity, listContactIdentities, sendContactIdentityVerification } from "@/services/contact-identities-service";
import { attachTagToContact, listContactTags, listTags, removeTagFromContact } from "@/services/tags-service";
import { createContactSubscription, listAllAppSubscriptions, listContactSubscriptions } from "@/services/subscriptions-service";
import { getVapidPublicKey } from "@/services/sdk-service";
import { buttonClass, DataTable, fieldClass, Notice, Panel, secondaryButtonClass, WorkspacePage, useWorkspaceScope } from "@/components/dashboard/workspace-common";
import type { ContactIdentityRecord, ContactRecord, SubscriptionRecord, TagRecord } from "@/types/dashboard";

const recordActionButtonClass = "inline-flex h-8 w-[calc(50%-0.25rem)] items-center justify-center rounded-lg border border-blue-500 bg-transparent px-2.5 text-xs font-medium text-blue-600 transition hover:border-blue-700 hover:text-blue-700 dark:border-blue-400 dark:text-blue-400 dark:hover:border-blue-300 dark:hover:text-blue-300 disabled:cursor-not-allowed disabled:opacity-60";
const CONTACTS_PER_PAGE = 10;

function apiErrorMessage(error: unknown, fallback: string) {
  const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null;
  return typeof detail === "string" ? detail : fallback;
}

async function getBrowserPushDetails() {
  if (!window.isSecureContext) throw new Error("Web Push requires HTTPS or localhost during development.");
  if (!("Notification" in window) || !("serviceWorker" in navigator) || !("PushManager" in window)) {
    throw new Error("This browser does not support Web Push.");
  }

  const permission = Notification.permission === "granted"
    ? "granted"
    : await Notification.requestPermission();
  if (permission !== "granted") throw new Error("Notification permission was not granted.");

  const { public_key: vapidPublicKey } = await getVapidPublicKey();
  const padding = "=".repeat((4 - (vapidPublicKey.length % 4)) % 4);
  const base64Key = (vapidPublicKey + padding).replace(/-/g, "+").replace(/_/g, "/");
  const applicationServerKey = Uint8Array.from(atob(base64Key), (character) => character.charCodeAt(0));
  const registration = await navigator.serviceWorker.register("/service-worker.js", { scope: "/" });
  await navigator.serviceWorker.ready;
  const subscription = await registration.pushManager.getSubscription()
    ?? await registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey });
  const details = subscription.toJSON();
  if (!details.endpoint || !details.keys?.p256dh || !details.keys.auth) {
    throw new Error("The browser returned an incomplete push subscription.");
  }
  return { endpoint: details.endpoint, keys: details.keys };
}

export default function ContactsPage() {
  const workspace = useWorkspaceScope();
  const [items, setItems] = useState<ContactRecord[]>([]);
  const [name, setName] = useState("");
  const [externalId, setExternalId] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [emailOptIn, setEmailOptIn] = useState(false);
  const [smsOptIn, setSmsOptIn] = useState(false);
  const [webPushOptIn, setWebPushOptIn] = useState(false);
  const [newCustomAttributes, setNewCustomAttributes] = useState("{}");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<"active" | "archived">("active");
  const [page, setPage] = useState(0);
  const [totalContacts, setTotalContacts] = useState(0);
  const [isLoadingContacts, setIsLoadingContacts] = useState(false);
  const [editingId, setEditingId] = useState("");
  const [editingName, setEditingName] = useState("");
  const [editingAttributes, setEditingAttributes] = useState("{}");
  const [feedback, setFeedback] = useState("");
  const [reload, setReload] = useState(0);
  const [tagContact, setTagContact] = useState<ContactRecord | null>(null);
  const [subscriptionContact, setSubscriptionContact] = useState<ContactRecord | null>(null);
  const [contactSubscriptions, setContactSubscriptions] = useState<SubscriptionRecord[]>([]);
  const [contactIdentities, setContactIdentities] = useState<ContactIdentityRecord[]>([]);
  const [sendingVerificationId, setSendingVerificationId] = useState("");
  const [subscriptionStatusByContact, setSubscriptionStatusByContact] = useState<Record<string, Partial<Record<"email" | "push" | "sms", "subscribed" | "unsubscribed">>>>({});
  const [loadingTags, setLoadingTags] = useState(false);
  const [loadingSubscriptions, setLoadingSubscriptions] = useState(false);
  const [allTags, setAllTags] = useState<TagRecord[]>([]);
  const [contactTags, setContactTags] = useState<TagRecord[]>([]);
  const [contactTagsByContact, setContactTagsByContact] = useState<Record<string, TagRecord[]>>({});
  const [phoneByContact, setPhoneByContact] = useState<Record<string, string>>({});
  const [emailByContact, setEmailByContact] = useState<Record<string, string>>({});
  const [tagChoice, setTagChoice] = useState("");

  useEffect(() => {
    let current = true;
    if (!workspace.scope) {
      setItems([]);
      setTotalContacts(0);
      return () => { current = false; };
    }
    setIsLoadingContacts(true);
    const filters = { ...workspace.scope, status, ...(search.trim() ? { search: search.trim() } : {}) };
    Promise.all([
      listContacts({ ...filters, limit: CONTACTS_PER_PAGE, offset: page * CONTACTS_PER_PAGE }),
      countContacts(filters),
    ])
      .then(([data, count]) => {
        if (!current) return;
        const lastPage = Math.max(0, Math.ceil(count / CONTACTS_PER_PAGE) - 1);
        if (page > lastPage) {
          setPage(lastPage);
          return;
        }
        setItems(data);
        setTotalContacts(count);
      })
      .catch(() => current && setFeedback("Unable to load contacts."))
      .finally(() => current && setIsLoadingContacts(false));
    return () => { current = false; };
  }, [workspace.scope, status, search, reload, page]);

  const totalPages = Math.ceil(totalContacts / CONTACTS_PER_PAGE);
  const pageWindowStart = Math.floor(page / 5) * 5;
  const visiblePages = Array.from(
    { length: Math.min(5, Math.max(0, totalPages - pageWindowStart)) },
    (_, index) => pageWindowStart + index,
  );

  useEffect(() => {
    setPage(0);
  }, [workspace.scope?.organization_id, workspace.scope?.app_id]);

  useEffect(() => {
    let current = true;
    if (!workspace.scope || items.length === 0) {
      Promise.resolve().then(() => {
        if (current) {
          setContactTagsByContact({});
          setPhoneByContact({});
          setEmailByContact({});
        }
      });
      return () => { current = false; };
    }

    Promise.all(items.map(async (contact) => {
      const [tags, identities] = await Promise.allSettled([
        listContactTags(contact.id, workspace.scope!),
        listContactIdentities(contact.id, workspace.scope!),
      ]);
      const phone = identities.status === "fulfilled"
        ? identities.value.find((identity) => identity.channel === "phone" && identity.is_primary)?.identifier
        : undefined;
      const emailAddress = identities.status === "fulfilled"
        ? identities.value.find((identity) => identity.channel === "email" && identity.is_primary)?.identifier
        : undefined;
      return {
        contactId: contact.id,
        tags: tags.status === "fulfilled" ? tags.value : [],
        phone,
        email: emailAddress,
      };
    })).then((entries) => {
      if (!current) return;
      setContactTagsByContact(Object.fromEntries(entries.map(({ contactId, tags }) => [contactId, tags])));
      setPhoneByContact(Object.fromEntries(entries.flatMap(({ contactId, phone }) => phone ? [[contactId, phone]] : [])));
      setEmailByContact(Object.fromEntries(entries.flatMap(({ contactId, email: emailAddress }) => emailAddress ? [[contactId, emailAddress]] : [])));
    });

    return () => { current = false; };
  }, [workspace.scope, items]);

  useEffect(() => {
    let current = true;
    if (!workspace.scope || !tagContact) return () => { current = false; };
    Promise.all([listTags({ ...workspace.scope, limit: 100, offset: 0 }), listContactTags(tagContact.id, workspace.scope)])
      .then(([tags, assigned]) => { if (current) { setAllTags(tags); setContactTags(assigned); setTagChoice(""); } })
      .catch((error: unknown) => current && setFeedback(apiErrorMessage(error, "Unable to load contact tags.")))
      .finally(() => current && setLoadingTags(false));
    return () => { current = false; };
  }, [workspace.scope, tagContact, reload]);

  useEffect(() => {
    let current = true;
    if (!workspace.scope || !subscriptionContact) return () => { current = false; };
    Promise.all([
      listContactSubscriptions(subscriptionContact.id, workspace.scope),
      listContactIdentities(subscriptionContact.id, workspace.scope),
    ])
      .then(([subscriptions, identities]) => {
        if (!current) return;
        setContactSubscriptions(subscriptions);
        setContactIdentities(identities);
      })
      .catch((error: unknown) => current && setFeedback(apiErrorMessage(error, "Unable to load this contact's subscriptions.")))
      .finally(() => current && setLoadingSubscriptions(false));
    return () => { current = false; };
  }, [workspace.scope, subscriptionContact, reload]);

  useEffect(() => {
    let current = true;
    if (!workspace.scope) return () => { current = false; };
    listAllAppSubscriptions(workspace.scope)
      .then((subscriptions) => {
        if (!current) return;
        const statuses: Record<string, Partial<Record<"email" | "push" | "sms", "subscribed" | "unsubscribed">>> = {};
        for (const subscription of subscriptions) {
          if (subscription.channel !== "email" && subscription.channel !== "push" && subscription.channel !== "sms") continue;
          statuses[subscription.contact_id] ??= {};
          statuses[subscription.contact_id][subscription.channel] = subscription.status;
        }
        setSubscriptionStatusByContact(statuses);
      })
      .catch((error: unknown) => current && setFeedback(apiErrorMessage(error, "Unable to load push subscription statuses.")));
    return () => { current = false; };
  }, [workspace.scope, reload]);

  useEffect(() => {
    if (!tagContact && !subscriptionContact) return;
    document.getElementById("contact-details-panel")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [tagContact, subscriptionContact]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!workspace.scope) return;
    const normalizedEmail = email.trim().toLowerCase();
    const normalizedPhone = phone.trim();
    if (emailOptIn && !normalizedEmail) {
      setFeedback("Enter an email address before selecting email subscription.");
      return;
    }
    if (smsOptIn && !normalizedPhone) {
      setFeedback("Enter a phone number before selecting SMS subscription.");
      return;
    }
    let customAttributes: Record<string, unknown>;
    try {
      const parsed: unknown = JSON.parse(newCustomAttributes);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        throw new Error("Custom attributes must be a JSON object.");
      }
      customAttributes = parsed as Record<string, unknown>;
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : "Enter valid JSON for custom attributes.");
      return;
    }
    let browserPushDetails: Awaited<ReturnType<typeof getBrowserPushDetails>> | null = null;
    if (webPushOptIn) {
      try {
        browserPushDetails = await getBrowserPushDetails();
      } catch (error: unknown) {
        setFeedback(error instanceof Error ? error.message : "Unable to prepare this browser for Web Push.");
        return;
      }
    }

    try {
      const contact = await createContact(workspace.scope, {
        full_name: name.trim(),
        external_id: externalId.trim() || null,
        custom_attributes: customAttributes,
      });
      const setupErrors: string[] = [];

      if (normalizedEmail) {
        try {
          const identity = await createContactIdentity(contact.id, workspace.scope, {
            channel: "email",
            identifier: normalizedEmail,
            is_primary: true,
          });
          if (emailOptIn) {
            const savedEmailSubscription = await createContactSubscription(contact.id, workspace.scope, {
              channel: "email",
              status: "subscribed",
              consent_source: "dashboard_contact_form",
              subscription_metadata: { source: "dashboard_contact_form" },
            });
            setSubscriptionStatusByContact((current) => ({
              ...current,
              [contact.id]: { ...current[contact.id], email: savedEmailSubscription.status },
            }));
          }
          await sendContactIdentityVerification(contact.id, identity.id, workspace.scope);
        } catch (error: unknown) {
          setupErrors.push(`email verification/setup: ${apiErrorMessage(error, "Unable to save the email address or send its verification email.")}`);
        }
      }

      if (normalizedPhone) {
        try {
          await createContactIdentity(contact.id, workspace.scope, {
            channel: "phone",
            identifier: normalizedPhone,
            is_primary: true,
          });
          if (smsOptIn) {
            const savedSmsSubscription = await createContactSubscription(contact.id, workspace.scope, {
              channel: "sms",
              status: "subscribed",
              consent_source: "dashboard_contact_form",
              subscription_metadata: { source: "dashboard_contact_form" },
            });
            setSubscriptionStatusByContact((current) => ({
              ...current,
              [contact.id]: { ...current[contact.id], sms: savedSmsSubscription.status },
            }));
          }
        } catch (error: unknown) {
          setupErrors.push(`SMS setup: ${apiErrorMessage(error, "Unable to save the phone number or SMS consent.")}`);
        }
      }

      if (browserPushDetails) {
        try {
          await createContactIdentity(contact.id, workspace.scope, {
            channel: "web_push",
            identifier: browserPushDetails.endpoint,
            is_primary: true,
            identity_metadata: { keys: browserPushDetails.keys },
          });
          const savedPushSubscription = await createContactSubscription(contact.id, workspace.scope, {
            channel: "push",
            status: "subscribed",
            consent_source: "browser_push_permission",
            subscription_metadata: { source: "dashboard_contact_form" },
          });
          setSubscriptionStatusByContact((current) => ({
            ...current,
            [contact.id]: { ...current[contact.id], push: savedPushSubscription.status },
          }));
        } catch (error: unknown) {
          const detail = apiErrorMessage(error, "Unable to register this browser for the contact.");
          const message = axios.isAxiosError(error) && error.response?.status === 409
            ? "This browser's push subscription is already linked to another contact. Use that contact or test with a fresh browser profile."
            : detail;
          setupErrors.push(`Web Push setup: ${message}`);
        }
      }

      setName("");
      setExternalId("");
      setEmail("");
      setPhone("");
      setEmailOptIn(false);
      setSmsOptIn(false);
      setWebPushOptIn(false);
      setNewCustomAttributes("{}");
      setReload((value) => value + 1);
      setFeedback(setupErrors.length
        ? `Contact added, but ${setupErrors.join("; ")}`
        : "Contact added with the selected subscription choices.");
    } catch (error: unknown) {
      setFeedback(apiErrorMessage(error, "Unable to add contact."));
    }
  }

  async function handleImport(file?: File) {
    if (!file || !workspace.scope) return;
    try { const result = await importContacts(workspace.scope, file); setFeedback(`Import complete: ${result.imported} imported, ${result.skipped_duplicates} duplicates skipped, ${result.failed} failed.`); setReload((v) => v + 1); }
    catch (error: unknown) { const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null; setFeedback(typeof detail === "string" ? detail : "Unable to import CSV. Check the supported columns and UTF-8 format."); }
  }

  async function handleExport() {
    if (!workspace.scope) return;
    try { const file = await exportContacts(workspace.scope); const url = URL.createObjectURL(file); const anchor = document.createElement("a"); anchor.href = url; anchor.download = "connectdrive_contacts.csv"; anchor.click(); URL.revokeObjectURL(url); }
    catch { setFeedback("Unable to export contacts."); }
  }

  return (
    <WorkspacePage title="Contacts" description="Create, search, update, archive, import, and export contacts for an app." scope={workspace}>
      {feedback && <Notice kind={feedback.includes("Unable") || feedback.includes("failed") || feedback.includes("not granted") || feedback.includes("Contact added, but") || feedback.includes("must be a JSON") || feedback.includes("Enter an email address") ? "error" : "success"}>{feedback}</Notice>}
      {workspace.scope && <Panel title="Add contact">
        <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm font-medium">Full name<input className={`${fieldClass} mt-1.5`} value={name} onChange={(event) => setName(event.target.value)} maxLength={200} /></label>
          <label className="text-sm font-medium">External ID<input className={`${fieldClass} mt-1.5`} value={externalId} onChange={(event) => setExternalId(event.target.value)} maxLength={255} /></label>
          <label className="text-sm font-medium sm:col-span-2">Email address<input type="email" className={`${fieldClass} mt-1.5`} value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" /></label>
          <label className="text-sm font-medium sm:col-span-2">Phone number<input type="tel" className={`${fieldClass} mt-1.5`} value={phone} onChange={(event) => setPhone(event.target.value)} autoComplete="tel" placeholder="+15551234567" /><span className="mt-1 block text-xs font-normal text-slate-500">Use an international number, including the + country code.</span></label>
          <fieldset className="space-y-3 rounded-lg border border-slate-200 p-4 dark:border-slate-700 sm:col-span-2">
            <legend className="px-1 text-sm font-semibold">Subscription choices</legend>
            <label className="flex items-start gap-3 text-sm">
              <input type="checkbox" className="mt-1 size-4 accent-blue-600" checked={emailOptIn} disabled={!email.trim()} onChange={(event) => setEmailOptIn(event.target.checked)} />
              <span><span className="font-medium">Subscribe to email</span><span className="block text-xs text-slate-500">Check this only after the contact has agreed to receive email. The address will still need verification before campaigns can send.</span></span>
            </label>
            <label className="flex items-start gap-3 text-sm">
              <input type="checkbox" className="mt-1 size-4 accent-blue-600" checked={smsOptIn} disabled={!phone.trim()} onChange={(event) => setSmsOptIn(event.target.checked)} />
              <span><span className="font-medium">Subscribe to SMS</span><span className="block text-xs text-slate-500">Select this only after the contact has explicitly agreed to receive SMS messages at this number.</span></span>
            </label>
            <label className="flex items-start gap-3 text-sm">
              <input type="checkbox" className="mt-1 size-4 accent-blue-600" checked={webPushOptIn} onChange={(event) => setWebPushOptIn(event.target.checked)} />
              <span><span className="font-medium">Subscribe this browser to Web Push</span><span className="block text-xs text-slate-500">On submit, this browser will ask for notification permission and register its push endpoint for this contact. A browser endpoint can be linked to only one contact in this app.</span></span>
            </label>
          </fieldset>
          <label className="text-sm font-medium sm:col-span-2">Custom attributes (JSON)<textarea aria-label="New contact custom attributes JSON" className={`${fieldClass} mt-1.5 min-h-28 py-2 font-mono`} value={newCustomAttributes} onChange={(event) => setNewCustomAttributes(event.target.value)} placeholder={'{\n  "plan": "pro",\n  "region": "Asia"\n}'} /><span className="mt-1 block text-xs font-normal text-slate-500">Enter a JSON object. Use {"{}"} if there are no custom attributes.</span></label>
          <button className={`${buttonClass} justify-self-start`}>Add contact</button>
        </form>
      </Panel>}
      <Panel title="Contact records" action={<div className="flex flex-wrap items-center gap-2"><label className={secondaryButtonClass + " cursor-pointer gap-2"}><Upload size={15} />Import CSV<input type="file" accept=".csv,text/csv" className="sr-only" onChange={(e) => { void handleImport(e.target.files?.[0]); e.currentTarget.value = ""; }} /></label><button type="button" className={secondaryButtonClass + " gap-2"} onClick={() => void handleExport()}><Download size={15} />Export CSV</button></div>}>
        <div className="mb-4 grid gap-3 sm:grid-cols-[1fr_180px]"><input className={fieldClass} placeholder="Search contacts" value={search} onChange={(e) => { setSearch(e.target.value); setPage(0); }} /><select className={fieldClass} value={status} onChange={(e) => { setStatus(e.target.value as "active" | "archived"); setPage(0); }}><option value="active">Active contacts</option><option value="archived">Archived contacts</option></select></div>
        {isLoadingContacts ? <p className="text-sm text-slate-500">Loading contacts…</p> : items.length === 0 ? <p className="text-sm text-slate-500">No contacts found.</p> : <DataTable headers={["External ID", "Contact details", "Subscription", "Tags", "Actions"]}>
          {items.map((contact) => {
            const subscriptionStatuses = subscriptionStatusByContact[contact.id] ?? {};
            const emailStatus = subscriptionStatuses.email;
            const pushStatus = subscriptionStatuses.push;
            const smsStatus = subscriptionStatuses.sms;
            const contactName = contact.full_name || [contact.first_name, contact.last_name].filter(Boolean).join(" ") || "Unnamed contact";
            const phone = phoneByContact[contact.id] || "—";
            const emailAddress = emailByContact[contact.id] || "—";
            const attributes = Object.entries(contact.custom_attributes ?? {});

            function openSubscriptions() {
              setFeedback("");
              setLoadingSubscriptions(true);
              setTagContact(null);
              setContactSubscriptions([]);
              setSubscriptionContact(contact);
            }

            return (
              <tr key={contact.id}>
                <td className="px-3 py-3 align-top">{contact.external_id || "—"}</td>
                <td className="min-w-72 px-3 py-3 align-top">
                  {editingId === contact.id ? (
                    <form
                      className="space-y-2.5"
                      onSubmit={async (event) => {
                        event.preventDefault();
                        let parsedAttributes: Record<string, unknown>;
                        try {
                          const parsed: unknown = JSON.parse(editingAttributes);
                          if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
                            throw new Error("Custom attributes must be a JSON object.");
                          }
                          parsedAttributes = parsed as Record<string, unknown>;
                        } catch (error) {
                          setFeedback(error instanceof Error ? error.message : "Enter valid JSON for custom attributes.");
                          return;
                        }
                        try {
                          await updateContact(contact.id, workspace.scope!, {
                            full_name: editingName,
                            custom_attributes: parsedAttributes,
                          });
                          setEditingId("");
                          setFeedback("Contact updated.");
                          setReload((value) => value + 1);
                        } catch {
                          setFeedback("Unable to update contact.");
                        }
                      }}
                    >
                      <label className="block text-xs font-medium">
                        Contact name
                        <input aria-label="Contact name" className={fieldClass + " mt-1"} value={editingName} onChange={(event) => setEditingName(event.target.value)} />
                      </label>
                      <p className="text-xs"><span className="font-semibold">Email:</span> {emailAddress}</p>
                      <p className="text-xs"><span className="font-semibold">Phone:</span> {phone}</p>
                      <label className="block text-xs font-medium">
                        Custom attributes (JSON)
                        <textarea aria-label="Custom attributes JSON" className={fieldClass + " mt-1 min-h-24 py-2 font-mono"} value={editingAttributes} onChange={(event) => setEditingAttributes(event.target.value)} />
                      </label>
                      <p className="text-xs text-slate-500"><span className="font-semibold">Created:</span> {new Date(contact.created_at).toLocaleDateString()}</p>
                      <div className="flex gap-2">
                        <button type="submit" className={buttonClass}>Save</button>
                        <button type="button" className={secondaryButtonClass} onClick={() => setEditingId("")}>Cancel</button>
                      </div>
                    </form>
                  ) : (
                    <dl className="space-y-1.5 text-xs">
                      <div><dt className="inline font-semibold">Name: </dt><dd className="inline">{contactName}</dd></div>
                      <div><dt className="inline font-semibold">Email: </dt><dd className="inline break-all">{emailAddress}</dd></div>
                      <div><dt className="inline font-semibold">Phone: </dt><dd className="inline whitespace-nowrap">{phone}</dd></div>
                      <div>
                        <dt className="font-semibold">Custom attributes:</dt>
                        {attributes.length ? (
                          <dl className="mt-1 space-y-1 pl-2">
                            {attributes.map(([key, value]) => (
                              <div key={key}>
                                <dt className="inline font-medium">{key}: </dt>
                                <dd className="inline break-all text-slate-600 dark:text-slate-300">{typeof value === "string" ? value : JSON.stringify(value)}</dd>
                              </div>
                            ))}
                          </dl>
                        ) : <dd className="inline pl-1 text-slate-400">—</dd>}
                      </div>
                      <div><dt className="inline font-semibold">Created: </dt><dd className="inline text-slate-500">{new Date(contact.created_at).toLocaleDateString()}</dd></div>
                    </dl>
                  )}
                </td>
                <td className="px-3 py-3 align-top">
                  <div className="flex flex-wrap gap-x-3 gap-y-1 text-xs">
                    {emailStatus === "subscribed" && <button type="button" className="font-semibold text-blue-700 underline underline-offset-2 hover:text-blue-900 dark:text-blue-400 dark:hover:text-blue-300" onClick={openSubscriptions}>Email</button>}
                    {pushStatus === "subscribed" && <button type="button" className="font-semibold text-blue-700 underline underline-offset-2 hover:text-blue-900 dark:text-blue-400 dark:hover:text-blue-300" onClick={openSubscriptions}>Web Push</button>}
                    {smsStatus === "subscribed" && <button type="button" className="font-semibold text-blue-700 underline underline-offset-2 hover:text-blue-900 dark:text-blue-400 dark:hover:text-blue-300" onClick={openSubscriptions}>SMS</button>}
                    {emailStatus !== "subscribed" && pushStatus !== "subscribed" && smsStatus !== "subscribed" && <span className="text-slate-400">—</span>}
                  </div>
                </td>
                <td className="px-3 py-3 align-top">
                  {contactTagsByContact[contact.id]?.length ? (
                    <div className="flex max-w-xs flex-wrap gap-1.5">
                      {contactTagsByContact[contact.id].map((tag) => (
                        <span key={tag.id} className="inline-flex items-center rounded-full border border-slate-200 px-2 py-0.5 text-xs" style={tag.color ? { borderColor: tag.color, color: tag.color } : undefined}>{tag.name}</span>
                      ))}
                    </div>
                  ) : <span className="text-xs text-slate-400">—</span>}
                </td>
                <td className="px-3 py-3 align-top">
                  <div className="flex flex-wrap gap-2">
                    <button type="button" aria-label={"Edit " + contactName} title="Edit contact" className={recordActionButtonClass} onClick={() => {
                      setEditingId(contact.id);
                      setEditingName(contact.full_name ?? [contact.first_name, contact.last_name].filter(Boolean).join(" "));
                      setEditingAttributes(JSON.stringify(contact.custom_attributes ?? {}, null, 2));
                    }}><Pencil size={20} /><span className="sr-only">Edit</span></button>
                    {contact.status === "active" && <button type="button" title="Archive contact" className={recordActionButtonClass} onClick={async () => {
                      if (!window.confirm("Archive " + (contactName || "this contact") + "?")) return;
                      try {
                        await archiveContact(contact.id, workspace.scope!);
                        setFeedback("Contact archived.");
                        setReload((value) => value + 1);
                      } catch (error: unknown) {
                        setFeedback(apiErrorMessage(error, "Unable to archive contact."));
                      }
                    }}><Archive size={20} /></button>}
                  </div>
                </td>
              </tr>
            );
          })}
        </DataTable>}
        {totalPages > 0 && <div className="mt-4 flex flex-col gap-3 text-sm sm:flex-row sm:items-center sm:justify-between">
          <p className="text-slate-500">Showing {page * CONTACTS_PER_PAGE + 1}–{page * CONTACTS_PER_PAGE + items.length} contacts · Page {page + 1}</p>
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" className={secondaryButtonClass} disabled={page === 0 || isLoadingContacts} onClick={() => setPage((current) => Math.max(0, current - 1))}>Previous</button>
            {visiblePages.map((pageNumber) => (
              <button
                key={pageNumber}
                type="button"
                aria-label={`Go to page ${pageNumber + 1}`}
                aria-current={pageNumber === page ? "page" : undefined}
                className={pageNumber === page ? buttonClass : secondaryButtonClass}
                disabled={isLoadingContacts}
                onClick={() => setPage(pageNumber)}
              >
                {pageNumber + 1}
              </button>
            ))}
            <button type="button" className={secondaryButtonClass} disabled={page >= totalPages - 1 || isLoadingContacts} onClick={() => setPage((current) => Math.min(totalPages - 1, current + 1))}>Next</button>
          </div>
        </div>}
        <p className="mt-4 text-xs text-slate-500">CSV import accepts UTF-8 files up to 5 MB with columns: external_id, first_name, last_name, full_name, custom_attributes. 10 contacts are shown per page.</p>
      </Panel>
      {tagContact && workspace.scope && <div id="contact-details-panel"><Panel title={`Tags for ${tagContact.full_name || "contact"}`} action={<button type="button" className={secondaryButtonClass} onClick={() => { setLoadingTags(false); setTagContact(null); }}>Close</button>}>
        {loadingTags ? <p className="text-sm text-slate-500">Loading contact tags…</p> : allTags.length === 0 ? <p className="text-sm text-slate-500">Create tags first to assign them to contacts.</p> : <div className="flex flex-wrap items-center gap-2"><select className={fieldClass + " max-w-xs"} value={tagChoice} onChange={(event) => setTagChoice(event.target.value)}><option value="">Choose a tag</option>{allTags.filter((tag) => !contactTags.some((assigned) => assigned.id === tag.id)).map((tag) => <option key={tag.id} value={tag.id}>{tag.name}</option>)}</select><button className={buttonClass} disabled={!tagChoice} onClick={async () => { try { await attachTagToContact(tagContact.id, tagChoice, workspace.scope!); setFeedback("Tag assigned."); setReload((v) => v + 1); } catch (error: unknown) { setFeedback(apiErrorMessage(error, "Unable to assign this tag.")); } }}>Assign tag</button></div>}
        <div className="mt-4 flex flex-wrap gap-2">{contactTags.map((tag) => <span key={tag.id} className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-sm"><span className="size-2.5 rounded-full" style={{ backgroundColor: tag.color || "#94a3b8" }} />{tag.name}<button aria-label={`Remove ${tag.name}`} className="text-slate-500 hover:text-red-600" onClick={async () => { try { await removeTagFromContact(tagContact.id, tag.id, workspace.scope!); setReload((v) => v + 1); } catch { setFeedback("Unable to remove this tag."); } }}>x</button></span>)}</div>
      </Panel></div>}
      {subscriptionContact && workspace.scope && <div id="contact-details-panel"><Panel title={`Subscriptions for ${subscriptionContact.full_name || subscriptionContact.external_id || "contact"}`} action={<button type="button" className={secondaryButtonClass} onClick={() => { setLoadingSubscriptions(false); setSubscriptionContact(null); }}>Close</button>}>
        <h3 className="mb-2 text-sm font-semibold">Email addresses</h3>
        {contactIdentities.filter((identity) => identity.channel === "email").length === 0 ? <p className="mb-4 text-sm text-slate-500">No email address is attached to this contact.</p> : <div className="mb-5 space-y-2">{contactIdentities.filter((identity) => identity.channel === "email").map((identity) => <div key={identity.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 p-3 text-sm dark:border-slate-700"><div><p className="break-all font-medium">{identity.identifier}</p><p className={identity.is_verified ? "text-xs text-emerald-700 dark:text-emerald-400" : "text-xs text-amber-700 dark:text-amber-400"}>{identity.is_verified ? "Verified" : "Verification pending"}</p></div>{!identity.is_verified && <button type="button" disabled={sendingVerificationId === identity.id} className={secondaryButtonClass} onClick={async () => { setSendingVerificationId(identity.id); try { const result = await sendContactIdentityVerification(subscriptionContact.id, identity.id, workspace.scope!); setFeedback(result.message); } catch (error: unknown) { setFeedback(apiErrorMessage(error, "Unable to send the verification email.")); } finally { setSendingVerificationId(""); } }}>{sendingVerificationId === identity.id ? "Sending…" : "Resend verification"}</button>}</div>)}</div>}
        {loadingSubscriptions ? <p className="text-sm text-slate-500">Loading subscriptions…</p> : contactSubscriptions.length === 0 ? <p className="text-sm text-slate-500">No subscription records exist for this contact. Browser registrations through the SDK create a Web Push subscription automatically.</p> : <DataTable headers={["Channel", "Status", "Consent source", "Consent date", "Metadata"]}>{contactSubscriptions.map((subscription) => <tr key={subscription.id}><td className="px-3 py-3 capitalize">{subscription.channel === "push" ? "Web Push" : subscription.channel.replaceAll("_", " ")}</td><td className="px-3 py-3 capitalize">{subscription.status}</td><td className="px-3 py-3">{subscription.consent_source || "—"}</td><td className="px-3 py-3">{subscription.consent_at ? new Date(subscription.consent_at).toLocaleString() : "—"}</td><td className="px-3 py-3 font-mono text-xs">{JSON.stringify(subscription.subscription_metadata)}</td></tr>)}</DataTable>}
        <p className="mt-3 text-xs text-slate-500">Subscription records are shown here per contact. Consent changes are recorded through the subscription API.</p>
      </Panel></div>}
    </WorkspacePage>
  );
}
