import { api } from "@/lib/api";
import type { UserResponse, UserUpdate } from "@/types/user";

export async function getProfile(): Promise<UserResponse> {
  const response = await api.get<UserResponse>("/users/profile");
  return response.data;
}

export async function updateProfile(
  data: UserUpdate,
): Promise<UserResponse> {
  const response = await api.patch<UserResponse>("/users/me", data);
  return response.data;
}
