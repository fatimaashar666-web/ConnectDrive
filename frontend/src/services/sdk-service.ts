import { api } from "@/lib/api";
import type { ApiKeyRecord, CreatedApiKey, UUID } from "@/types/dashboard";

export async function listApiKeys(appId: UUID, organizationId: UUID): Promise<ApiKeyRecord[]> {
  return (await api.get<ApiKeyRecord[]>(`/apps/${appId}/api-keys`, { params: { organization_id: organizationId } })).data;
}

export async function createApiKey(
  appId: UUID,
  organizationId: UUID,
  data: { name: string; key_type: "public" | "secret"; expires_at?: string | null },
): Promise<CreatedApiKey> {
  return (await api.post<CreatedApiKey>(`/apps/${appId}/api-keys`, data, { params: { organization_id: organizationId } })).data;
}

export async function revokeApiKey(appId: UUID, organizationId: UUID, keyId: UUID): Promise<ApiKeyRecord> {
  return (await api.post<ApiKeyRecord>(`/apps/${appId}/api-keys/${keyId}/revoke`, undefined, { params: { organization_id: organizationId } })).data;
}

export async function deleteApiKey(appId: UUID, organizationId: UUID, keyId: UUID): Promise<void> {
  await api.delete(`/apps/${appId}/api-keys/${keyId}`, { params: { organization_id: organizationId } });
}

export async function getVapidPublicKey(): Promise<{ public_key: string }> {
  return (await api.get<{ public_key: string }>("/push/vapid-public-key")).data;
}
