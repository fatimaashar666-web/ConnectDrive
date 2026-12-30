import { api } from "@/lib/api";
import type { EventDefinitionCreate, EventDefinitionRecord, EventDefinitionUpdate, ListParams, WorkspaceParams, UUID } from "@/types/dashboard";

type EventDefinitionListParams = ListParams & { status?: "active" | "archived" };

export async function listEventDefinitions(params: EventDefinitionListParams): Promise<EventDefinitionRecord[]> {
  return (await api.get<EventDefinitionRecord[]>("/event-definitions", { params })).data;
}

export async function createEventDefinition(params: WorkspaceParams, data: EventDefinitionCreate): Promise<EventDefinitionRecord> {
  return (await api.post<EventDefinitionRecord>("/event-definitions", data, { params })).data;
}

export async function updateEventDefinition(id: UUID, params: WorkspaceParams, data: EventDefinitionUpdate): Promise<EventDefinitionRecord> {
  return (await api.patch<EventDefinitionRecord>(`/event-definitions/${id}`, data, { params })).data;
}

export async function archiveEventDefinition(id: UUID, params: WorkspaceParams): Promise<EventDefinitionRecord> {
  return (await api.post<EventDefinitionRecord>(`/event-definitions/${id}/archive`, undefined, { params })).data;
}
