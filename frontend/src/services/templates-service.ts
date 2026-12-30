import { api } from "@/lib/api";
import type { TemplateCreate, TemplateRecord, TemplateUpdate, UUID, WorkspaceParams } from "@/types/dashboard";

export async function listTemplates(params: WorkspaceParams): Promise<TemplateRecord[]> {
  return (await api.get<TemplateRecord[]>("/templates", { params })).data;
}

export async function createTemplate(params: WorkspaceParams, data: TemplateCreate): Promise<TemplateRecord> {
  return (await api.post<TemplateRecord>("/templates", data, { params })).data;
}

export async function updateTemplate(id: UUID, params: WorkspaceParams, data: TemplateUpdate): Promise<TemplateRecord> {
  return (await api.patch<TemplateRecord>(`/templates/${id}`, data, { params })).data;
}

export async function deleteTemplate(id: UUID, params: WorkspaceParams): Promise<void> {
  await api.delete(`/templates/${id}`, { params });
}
