import { api } from "@/lib/api";

interface PasswordChangeResponse {
  message: string;
}

export async function changePassword(
  currentPassword: string,
  newPassword: string,
): Promise<PasswordChangeResponse> {
  const response = await api.patch<PasswordChangeResponse>(
    "/account/password",
    {
      current_password: currentPassword,
      new_password: newPassword,
    },
  );

  return response.data;
}

export async function deleteAccount(currentPassword: string): Promise<void> {
  await api.delete("/account/", {
    data: { current_password: currentPassword },
  });
}
