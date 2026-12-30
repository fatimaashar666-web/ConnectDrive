import { api } from "@/lib/api";
import type { CampaignAnalytics, CampaignBatchResult, CampaignCreate, CampaignRecipientPreparation, CampaignRecord, CampaignRunRecord, CampaignUpdate, UUID, WorkspaceParams } from "@/types/dashboard";

export async function listCampaigns(params: WorkspaceParams): Promise<CampaignRecord[]> {
  return (await api.get<CampaignRecord[]>("/campaigns", { params })).data;
}

export async function createCampaign(params: WorkspaceParams, data: CampaignCreate): Promise<CampaignRecord> {
  return (await api.post<CampaignRecord>("/campaigns", data, { params })).data;
}

export async function updateCampaign(id: UUID, params: WorkspaceParams, data: CampaignUpdate): Promise<CampaignRecord> {
  return (await api.patch<CampaignRecord>(`/campaigns/${id}`, data, { params })).data;
}

export async function deleteCampaign(id: UUID, params: WorkspaceParams): Promise<void> {
  await api.delete(`/campaigns/${id}`, { params });
}

export async function getCampaignAnalytics(id: UUID, params: WorkspaceParams): Promise<CampaignAnalytics> {
  return (await api.get<CampaignAnalytics>(`/campaigns/${id}/analytics`, { params })).data;
}

export async function createCampaignRun(id: UUID, params: WorkspaceParams): Promise<CampaignRunRecord> {
  return (await api.post<CampaignRunRecord>(`/campaigns/${id}/runs`, undefined, { params })).data;
}

export async function createCampaignRecipients(id: UUID, params: WorkspaceParams): Promise<CampaignRecipientPreparation> {
  return (await api.post<CampaignRecipientPreparation>(`/campaigns/runs/${id}/recipients`, undefined, { params })).data;
}

export interface CampaignRunRecipient {
  status: string;
  error_message: string | null;
}

export async function listCampaignRunRecipients(id: UUID, params: WorkspaceParams): Promise<CampaignRunRecipient[]> {
  return (await api.get<CampaignRunRecipient[]>(`/campaigns/runs/${id}/recipients`, { params: { ...params, limit: 500 } })).data;
}

export async function processCampaignRun(id: UUID, params: WorkspaceParams, batchSize = 500): Promise<CampaignBatchResult> {
  return (await api.post<CampaignBatchResult>(`/campaigns/runs/${id}/process`, undefined, { params: { ...params, batch_size: batchSize } })).data;
}
