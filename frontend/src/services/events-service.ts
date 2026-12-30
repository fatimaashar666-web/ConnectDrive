import { api } from "@/lib/api";
import type { EventAnalytics, EventCreate, EventRecord, ListParams, UUID, WorkspaceParams } from "@/types/dashboard";

type EventListParams = ListParams & { name?: string; contact_id?: UUID; event_definition_id?: UUID };

export async function listEvents(params: EventListParams): Promise<EventRecord[]> {
  return (await api.get<EventRecord[]>("/events", { params })).data;
}

export async function createEvent(params: WorkspaceParams, data: EventCreate): Promise<EventRecord> {
  return (await api.post<EventRecord>("/events", data, { params })).data;
}

export async function getEventAnalytics(params: WorkspaceParams): Promise<EventAnalytics> {
  return (await api.get<EventAnalytics>("/events/analytics", { params })).data;
}
