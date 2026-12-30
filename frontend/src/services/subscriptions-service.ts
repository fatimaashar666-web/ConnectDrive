import { api } from "@/lib/api";
import type { ListParams, SubscriptionCreate, SubscriptionRecord, UUID, WorkspaceParams } from "@/types/dashboard";

export async function listAppSubscriptions(params: ListParams): Promise<SubscriptionRecord[]> {
  return (await api.get<SubscriptionRecord[]>("/subscriptions", { params })).data;
}

export async function listAllAppSubscriptions(params: WorkspaceParams): Promise<SubscriptionRecord[]> {
  const subscriptions: SubscriptionRecord[] = [];
  const limit = 500;
  let offset = 0;

  while (true) {
    const page = await listAppSubscriptions({ ...params, limit, offset });
    subscriptions.push(...page);
    if (page.length < limit) return subscriptions;
    offset += page.length;
  }
}

export async function listContactSubscriptions(contactId: UUID, params: WorkspaceParams): Promise<SubscriptionRecord[]> {
  return (await api.get<SubscriptionRecord[]>(`/contacts/${contactId}/subscriptions`, { params })).data;
}

export async function createContactSubscription(
  contactId: UUID,
  params: WorkspaceParams,
  data: SubscriptionCreate,
): Promise<SubscriptionRecord> {
  return (await api.post<SubscriptionRecord>(`/contacts/${contactId}/subscriptions`, data, { params })).data;
}
