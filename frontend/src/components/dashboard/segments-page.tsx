"use client";

import { useEffect, useState, type FormEvent } from "react";
import axios from "axios";
import {
  addSegmentRule,
  createSegment,
  deleteSegment,
  deleteSegmentRule,
  getSegmentCount,
  listSegmentRules,
  listSegments,
} from "@/services/segments-service";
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
import type { SegmentRecord, SegmentRuleRecord } from "@/types/dashboard";

const ruleFields = [
  "contact.first_name",
  "contact.last_name",
  "contact.external_id",
  "contact.status",
  "contact.created_at",
  "identity.email",
  "identity.phone",
  "subscription.email.status",
  "subscription.push.status",
  "subscription.sms.status",
  "contact.custom_attributes.my_field",
];
const ruleOperators = ["equals", "not_equals", "contains", "not_contains", "in", "not_in", "exists", "not_exists"];

function errorMessage(error: unknown, fallback: string) {
  const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => item && typeof item === "object" && "msg" in item ? item.msg : null)
      .filter((message): message is string => typeof message === "string");
    if (messages.length) return messages.join(" ");
  }
  return fallback;
}

export default function SegmentsPage() {
  const workspace = useWorkspaceScope();
  const [segments, setSegments] = useState<SegmentRecord[]>([]);
  const [selected, setSelected] = useState("");
  const [rules, setRules] = useState<SegmentRuleRecord[]>([]);
  const [count, setCount] = useState<number | null>(null);
  const [countError, setCountError] = useState("");
  const [refreshingCount, setRefreshingCount] = useState(false);
  const [deletingSegment, setDeletingSegment] = useState(false);
  const [deletingRuleId, setDeletingRuleId] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [field, setField] = useState("contact.first_name");
  const [operator, setOperator] = useState("equals");
  const [value, setValue] = useState("");
  const [feedback, setFeedback] = useState("");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let current = true;
    if (!workspace.scope) return () => { current = false; };
    listSegments(workspace.scope)
      .then((data) => {
        if (!current) return;
        setSegments(data);
        setSelected((previous) => data.some((segment) => segment.id === previous) ? previous : data[0]?.id ?? "");
      })
      .catch(() => current && setFeedback("Unable to load segments."));
    return () => { current = false; };
  }, [workspace.scope, reload]);

  useEffect(() => {
    let current = true;
    if (!workspace.scope || !selected) return () => { current = false; };
    Promise.allSettled([
      listSegmentRules(selected, workspace.scope),
      getSegmentCount(selected, workspace.scope),
    ]).then(([rulesResult, countResult]) => {
      if (!current) return;
      if (rulesResult.status === "fulfilled") setRules(rulesResult.value);
      else setFeedback(errorMessage(rulesResult.reason, "Unable to load segment rules."));
      if (countResult.status === "fulfilled") {
        setCount(countResult.value.total);
        setCountError("");
      } else {
        setCount(null);
        setCountError(errorMessage(countResult.reason, "Unable to calculate this segment's count."));
      }
    });
    return () => { current = false; };
  }, [workspace.scope, selected, reload]);

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace.scope) return;
    try {
      const segment = await createSegment(workspace.scope, {
        name,
        description: description || null,
        segment_type: "dynamic",
      });
      setName("");
      setDescription("");
      setSelected(segment.id);
      setReload((current) => current + 1);
    } catch (error: unknown) {
      setFeedback(errorMessage(error, "Unable to create segment."));
    }
  }

  async function addRule(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace.scope || !selected) return;
    try {
      const parsedValue = operator === "exists" || operator === "not_exists"
        ? null
        : operator === "in" || operator === "not_in"
          ? value.split(",").map((item) => item.trim()).filter(Boolean)
          : value;
      await addSegmentRule(selected, workspace.scope, {
        field,
        operator,
        value: { value: parsedValue },
        logical_group: 0,
        position: rules.length,
      });
      setValue("");
      setReload((current) => current + 1);
    } catch (error: unknown) {
      setFeedback(errorMessage(error, "Unable to add this rule. Check the field, operator, and value."));
    }
  }

  async function refreshCount() {
    if (!workspace.scope || !selected) return;
    setRefreshingCount(true);
    setCountError("");
    try {
      const result = await getSegmentCount(selected, workspace.scope);
      setCount(result.total);
    } catch (error: unknown) {
      setCountError(errorMessage(error, "Unable to calculate this segment's count."));
    } finally {
      setRefreshingCount(false);
    }
  }

  async function removeSegment() {
    if (!workspace.scope || !selected) return;
    const segment = segments.find((item) => item.id === selected);
    if (!segment || !window.confirm(`Delete segment “${segment.name}” and all of its rules?`)) return;
    setDeletingSegment(true);
    try {
      await deleteSegment(segment.id, workspace.scope);
      setSelected("");
      setRules([]);
      setCount(null);
      setReload((current) => current + 1);
    } catch (error: unknown) {
      setFeedback(errorMessage(error, "Unable to delete segment."));
    } finally {
      setDeletingSegment(false);
    }
  }

  async function removeRule(rule: SegmentRuleRecord) {
    if (!workspace.scope || !selected) return;
    if (!window.confirm(`Delete the rule “${rule.field} ${rule.operator}”?`)) return;
    setDeletingRuleId(rule.id);
    try {
      await deleteSegmentRule(selected, rule.id, workspace.scope);
      setReload((current) => current + 1);
    } catch (error: unknown) {
      setFeedback(errorMessage(error, "Unable to delete segment rule."));
    } finally {
      setDeletingRuleId("");
    }
  }

  return (
    <WorkspacePage
      title="Segments"
      description="Build dynamic contact groups from supported contact, identity, subscription, and custom attribute fields."
      scope={workspace}
    >
      {feedback && <Notice kind="error">{feedback}</Notice>}
      {workspace.scope && <Panel title="Create dynamic segment">
        <form onSubmit={create} className="grid gap-3 sm:grid-cols-[1fr_2fr_auto]">
          <input className={fieldClass} placeholder="Segment name" value={name} onChange={(event) => setName(event.target.value)} required />
          <input className={fieldClass} placeholder="Description (optional)" value={description} onChange={(event) => setDescription(event.target.value)} />
          <button className={buttonClass}>Create segment</button>
        </form>
      </Panel>}
      <Panel
        title="Segment rules"
        action={segments.length > 0 && <div className="flex flex-wrap items-center gap-2">
          <select aria-label="Selected segment" className={`${fieldClass} min-w-40 max-w-xs`} value={selected} onChange={(event) => setSelected(event.target.value)}>
            {segments.map((segment) => <option key={segment.id} value={segment.id}>{segment.name}</option>)}
          </select>
          <button type="button" className={secondaryButtonClass} onClick={() => void removeSegment()} disabled={deletingSegment}>
            {deletingSegment ? "Deleting…" : "Delete segment"}
          </button>
        </div>}
      >
        {!selected ? <p className="text-sm text-slate-500">Create a dynamic segment to add rules.</p> : <>
          <div className="mb-4 rounded-lg bg-blue-50 px-4 py-3 text-sm text-blue-900 dark:bg-blue-950/30 dark:text-blue-200">
            {count === null ? "Count unavailable" : `${count.toLocaleString()} matching contacts`} · {segments.find((segment) => segment.id === selected)?.status}
          </div>
          {countError && <div className="mb-4"><Notice kind="info">{countError === "A segment must have at least one rule."
            ? "Add at least one rule before the backend can calculate matching contacts."
            : countError}</Notice></div>}
          <form onSubmit={addRule} className="grid gap-3 border-b border-slate-100 pb-5 dark:border-slate-800 sm:grid-cols-[1.4fr_1fr_1fr_auto]">
            <select className={fieldClass} value={field} onChange={(event) => setField(event.target.value)}>
              {ruleFields.map((item) => <option key={item} value={item}>{item === "subscription.push.status" ? "Web Push subscription status" : item}</option>)}
            </select>
            <select className={fieldClass} value={operator} onChange={(event) => setOperator(event.target.value)}>
              {ruleOperators.map((item) => <option key={item}>{item}</option>)}
            </select>
            <input
              className={fieldClass}
              value={value}
              onChange={(event) => setValue(event.target.value)}
              placeholder={operator === "in" || operator === "not_in" ? "Values, comma separated" : "Rule value"}
              disabled={operator === "exists" || operator === "not_exists"}
              required={operator !== "exists" && operator !== "not_exists"}
            />
            <button className={buttonClass}>Add rule</button>
          </form>
          {rules.length === 0
            ? <p className="pt-4 text-sm text-slate-500">No rules yet. Add a rule to calculate which contacts match this segment.</p>
            : <DataTable headers={["Field", "Operator", "Value", "Group", "Actions"]}>
                {rules.map((rule) => <tr key={rule.id}>
                  <td className="px-3 py-3">{rule.field}</td>
                  <td className="px-3 py-3">{rule.operator}</td>
                  <td className="px-3 py-3">{JSON.stringify(rule.value.value ?? "")}</td>
                  <td className="px-3 py-3">{rule.logical_group}</td>
                  <td className="px-3 py-3"><button type="button" className={secondaryButtonClass} onClick={() => void removeRule(rule)} disabled={deletingRuleId === rule.id}>
                    {deletingRuleId === rule.id ? "Deleting…" : "Delete"}
                  </button></td>
                </tr>)}
              </DataTable>}
          {rules.length > 0 && <button type="button" className={`${secondaryButtonClass} mt-4`} onClick={() => void refreshCount()} disabled={refreshingCount}>
            {refreshingCount ? "Refreshing…" : "Refresh count"}
          </button>}
        </>}
      </Panel>
    </WorkspacePage>
  );
}
