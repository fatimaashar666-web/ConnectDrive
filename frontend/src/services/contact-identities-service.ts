import { api } from "@/lib/api";
import type { ContactIdentityCreate, ContactIdentityRecord, UUID, WorkspaceParams } from "@/types/dashboard";

export async function createContactIdentity(
  contactId: UUID,
  params: WorkspaceParams,
  data: ContactIdentityCreate,
): Promise<ContactIdentityRecord> {
  return (await api.post<ContactIdentityRecord>(`/contacts/${contactId}/identities`, data, { params })).data;
}

export async function listContactIdentities(contactId: UUID, params: WorkspaceParams): Promise<ContactIdentityRecord[]> {
  return (await api.get<ContactIdentityRecord[]>(`/contacts/${contactId}/identities`, { params })).data;
}

export async function sendContactIdentityVerification(
  contactId: UUID,
  identityId: UUID,
  params: WorkspaceParams,
): Promise<{ message: string }> {
  return (await api.post<{ message: string }>(`/contacts/${contactId}/identities/${identityId}/send-verification`, undefined, { params })).data;
}

export async function verifyContactIdentityEmail(token: string): Promise<{ message: string }> {
  return (await api.post<{ message: string }>("/contact-identities/verify-email", { token })).data;
}
