import { api } from "@/lib/api";
import type { ContactCreate, ContactImportResult, ContactRecord, ContactUpdate, ListParams, UUID, WorkspaceParams } from "@/types/dashboard";

type ContactListParams = ListParams & { search?: string; status?: "active" | "archived" };
type ContactCountParams = WorkspaceParams & { search?: string; status?: "active" | "archived" };

export async function listContacts(params: ContactListParams): Promise<ContactRecord[]> {
  return (await api.get<ContactRecord[]>("/contacts", { params })).data;
}

export async function countContacts(params: ContactCountParams): Promise<number> {
  const response = await api.get<{ count: number }>("/contacts/count", { params });
  return response.data.count;
}

export async function createContact(params: WorkspaceParams, data: ContactCreate): Promise<ContactRecord> {
  return (await api.post<ContactRecord>("/contacts", data, { params })).data;
}

export async function updateContact(id: UUID, params: WorkspaceParams, data: ContactUpdate): Promise<ContactRecord> {
  return (await api.patch<ContactRecord>(`/contacts/${id}`, data, { params })).data;
}

export async function archiveContact(id: UUID, params: WorkspaceParams): Promise<ContactRecord> {
  return (await api.post<ContactRecord>(`/contacts/${id}/archive`, undefined, { params })).data;
}

export async function importContacts(params: WorkspaceParams, file: File): Promise<ContactImportResult> {
  const body = new FormData();
  body.append("file", file);
  return (await api.post<ContactImportResult>("/contacts/import", body, {
    params,
    headers: { "Content-Type": "multipart/form-data" },
  })).data;
}

export async function exportContacts(params: WorkspaceParams): Promise<Blob> {
  return (await api.get<Blob>("/contacts/export", { params, responseType: "blob" })).data;
}
