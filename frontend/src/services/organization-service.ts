import { api } from "@/lib/api";
import type {
  OrganizationCreate,
  OrganizationInviteRecord,
  OrganizationMemberRecord,
  OrganizationRecord,
  OrganizationUpdate,
  UUID,
} from "@/types/dashboard";

export async function listOrganizations(): Promise<OrganizationRecord[]> {
  return (await api.get<OrganizationRecord[]>("/organizations")).data;
}

export async function createOrganization(data: OrganizationCreate): Promise<OrganizationRecord> {
  return (await api.post<OrganizationRecord>("/organizations", data)).data;
}

export async function updateOrganization(id: UUID, data: OrganizationUpdate): Promise<OrganizationRecord> {
  return (await api.patch<OrganizationRecord>(`/organizations/${id}`, data)).data;
}

export async function changeOrganizationStatus(id: UUID, action: "suspend" | "reactivate"): Promise<OrganizationRecord> {
  return (await api.post<OrganizationRecord>(`/organizations/${id}/${action}`)).data;
}

export async function listOrganizationMembers(id: UUID): Promise<OrganizationMemberRecord[]> {
  return (await api.get<OrganizationMemberRecord[]>(`/organizations/${id}/members`)).data;
}

export async function inviteOrganizationMember(
  id: UUID,
  email: string,
  role: "admin" | "member",
): Promise<OrganizationInviteRecord> {
  return (await api.post<OrganizationInviteRecord>(`/organizations/${id}/invites`, { email, role })).data;
}

export async function listOrganizationInvites(id: UUID): Promise<OrganizationInviteRecord[]> {
  return (await api.get<OrganizationInviteRecord[]>(`/organizations/${id}/invites`)).data;
}

export async function revokeOrganizationInvite(organizationId: UUID, inviteId: UUID): Promise<OrganizationInviteRecord> {
  return (await api.post<OrganizationInviteRecord>(`/organizations/${organizationId}/invites/${inviteId}/revoke`)).data;
}

export async function updateOrganizationMemberRole(
  organizationId: UUID,
  memberId: UUID,
  role: "admin" | "member",
): Promise<OrganizationMemberRecord> {
  return (await api.patch<OrganizationMemberRecord>(`/organizations/${organizationId}/members/${memberId}/role`, { role })).data;
}

export async function removeOrganizationMember(organizationId: UUID, memberId: UUID): Promise<void> {
  await api.delete(`/organizations/${organizationId}/members/${memberId}`);
}
