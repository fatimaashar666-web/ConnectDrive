import { api } from "@/lib/api";
import type { ContactTagRecord, ListParams, TagCreate, TagRecord, TagUpdate, UUID, WorkspaceParams } from "@/types/dashboard";

export async function listTags(params: ListParams): Promise<TagRecord[]> {
  return (await api.get<TagRecord[]>("/tags", { params })).data;
}

export async function createTag(params: WorkspaceParams, data: TagCreate): Promise<TagRecord> {
  return (await api.post<TagRecord>("/tags", data, { params })).data;
}

export async function updateTag(id: UUID, params: WorkspaceParams, data: TagUpdate): Promise<TagRecord> {
  return (await api.patch<TagRecord>(`/tags/${id}`, data, { params })).data;
}

export async function deleteTag(id: UUID, params: WorkspaceParams): Promise<void> {
  await api.delete(`/tags/${id}`, { params });
}

export async function listContactTags(contactId: UUID, params: WorkspaceParams): Promise<TagRecord[]> {
  return (await api.get<TagRecord[]>(`/contacts/${contactId}/tags`, { params })).data;
}

export async function attachTagToContact(contactId: UUID, tagId: UUID, params: WorkspaceParams): Promise<ContactTagRecord> {
  return (await api.post<ContactTagRecord>(`/contacts/${contactId}/tags/${tagId}`, undefined, { params })).data;
}

export async function removeTagFromContact(contactId: UUID, tagId: UUID, params: WorkspaceParams): Promise<void> {
  await api.delete(`/contacts/${contactId}/tags/${tagId}`, { params });
}
