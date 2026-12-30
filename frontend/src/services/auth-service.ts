import { api } from "@/lib/api";

import type {
  UserRegister,
  UserLogin,
  UserResponse,
  UserUpdate,
  RegisterResponse,
  CookieLoginResponse,
  TokenResponse,
  RefreshTokenRequest
} from "@/types/user";

export async function registerUser(data: UserRegister): Promise<RegisterResponse> {
  const response = await api.post<RegisterResponse>("/auth/register", data);
  return response.data;
}

export async function loginUser(data: UserLogin): Promise<CookieLoginResponse> {
  const body = new URLSearchParams({
    username: data.email.trim().toLowerCase(),
    password: data.password,
  });
  const response = await api.post<CookieLoginResponse>("/auth/login", body, {
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
      "X-Auth-Transport": "cookie",
    },
  });
  return response.data;
}

export async function requestPasswordReset(
  email: string
): Promise<{ message: string }> {
  const response = await api.post<{ message: string }>(
    "/auth/forgot-password",
    { email }
  );

  return response.data;
}

export async function resetPassword(
  token: string,
  newPassword: string
): Promise<{ message: string }> {
  const response = await api.post<{ message: string }>(
    "/auth/reset-password",
    { token, new_password: newPassword }
  );

  return response.data;
}

export async function verifyEmail(
  token: string
): Promise<{ message: string }> {
  const response = await api.get<{ message: string }>(
    "/auth/verify-email",
    { params: { token } }
  );

  return response.data;
}

export async function resendVerificationEmail(
  email: string
): Promise<string> {
  const response = await api.post<{message: string;}>("/auth/resend-verification", { email });

  return response.data.message;
}

//get the currently authenticated user
export async function getCurrentUser(): Promise<UserResponse> {
  const response = await api.get<UserResponse>("/users/profile");

  return response.data;
}

export async function updateMyProfile(
  data: UserUpdate
): Promise<UserResponse> {
  const response = await api.patch<UserResponse>("/users/me", data);
  return response.data;
}

export async function changeMyPassword(data: {
  current_password: string;
  new_password: string;
}): Promise<{ message: string }> {
  const response = await api.post<{ message: string }>(
    "/auth/me/change-password",
    data
  );
  return response.data;
}

export async function sendMyVerificationEmail(): Promise<{ message: string }> {
  const response = await api.post<{ message: string }>(
    "/users/me/send-verification"
  );
  return response.data;
}

// Refresh the access token
export async function refreshAccessToken(data: RefreshTokenRequest): Promise<TokenResponse> {
  const response = await api.post<TokenResponse>(
    "/auth/refresh",
    data
  );

  return response.data;
}

// Log out
export async function logoutUser(): Promise<void> {
  await api.post("/auth/logout");
}
