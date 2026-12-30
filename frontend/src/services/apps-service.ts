import { api } from "@/lib/api";
import type { AppCreate, AppRecord, AppUpdate, UUID } from "@/types/dashboard";

export async function listApps(organizationId: UUID): Promise<AppRecord[]> {
  return (await api.get<AppRecord[]>("/apps", { params: { organization_id: organizationId } })).data;
}

export async function createApp(data: AppCreate): Promise<AppRecord> {
  return (await api.post<AppRecord>("/apps", data)).data;
}

export async function updateApp(id: UUID, organizationId: UUID, data: AppUpdate): Promise<AppRecord> {
  return (await api.patch<AppRecord>(`/apps/${id}`, data, { params: { organization_id: organizationId } })).data;
}

export async function updateAppStatus(
  id: UUID,
  organizationId: UUID,
  status: "active" | "paused" | "archived",
): Promise<AppRecord> {
  return (await api.patch<AppRecord>(`/apps/${id}/status`, { status }, { params: { organization_id: organizationId } })).data;
}
