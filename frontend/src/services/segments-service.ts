import { api } from "@/lib/api";
import type { SegmentCreate, SegmentRecord, SegmentRuleCreate, SegmentRuleRecord, UUID, WorkspaceParams } from "@/types/dashboard";

export async function listSegments(params: WorkspaceParams): Promise<SegmentRecord[]> {
  return (await api.get<SegmentRecord[]>("/segments", { params })).data;
}

export async function createSegment(params: WorkspaceParams, data: SegmentCreate): Promise<SegmentRecord> {
  return (await api.post<SegmentRecord>("/segments", data, { params })).data;
}

export async function deleteSegment(id: UUID, params: WorkspaceParams): Promise<void> {
  await api.delete(`/segments/${id}`, { params });
}

export async function listSegmentRules(id: UUID, params: WorkspaceParams): Promise<SegmentRuleRecord[]> {
  return (await api.get<SegmentRuleRecord[]>(`/segments/${id}/rules`, { params })).data;
}

export async function addSegmentRule(id: UUID, params: WorkspaceParams, data: SegmentRuleCreate): Promise<SegmentRuleRecord> {
  return (await api.post<SegmentRuleRecord>(`/segments/${id}/rules`, data, { params })).data;
}

export async function deleteSegmentRule(
  segmentId: UUID,
  ruleId: UUID,
  params: WorkspaceParams,
): Promise<void> {
  await api.delete(`/segments/${segmentId}/rules/${ruleId}`, { params });
}

export async function getSegmentCount(id: UUID, params: WorkspaceParams): Promise<{ segment_id: UUID; total: number }> {
  return (await api.get<{ segment_id: UUID; total: number }>(`/segments/${id}/count`, { params })).data;
}
