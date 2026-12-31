
import {
  api,
  saveCsrfToken,
  clearCsrfToken,
} from "@/lib/api";

import type {
  UserRegister,
  UserLogin,
  UserResponse,
  UserUpdate,
  RegisterResponse,
  CookieLoginResponse,
  CookieRefreshResponse,
} from "@/types/user";

export async function registerUser(
  data: UserRegister
): Promise<RegisterResponse> {
  const response = await api.post<RegisterResponse>(
    "/auth/register",
    data
  );

  return response.data;
}

export async function loginUser(
  data: UserLogin
): Promise<CookieLoginResponse> {
  const body = new URLSearchParams({
    username: data.email.trim().toLowerCase(),
    password: data.password,
  });

  const response = await api.post<CookieLoginResponse>(
    "/auth/login",
    body,
    {
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Auth-Transport": "cookie",
      },
    }
  );

  if (!response.data.csrf_token) {
    throw new Error(
      "Login succeeded, but the server did not return a CSRF token."
    );
  }

  saveCsrfToken(response.data.csrf_token);

  return response.data;
}

export async function getCurrentUser(): Promise<UserResponse> {
  const response = await api.get<UserResponse>("/users/profile");

  return response.data;
}

export async function updateCurrentUser(
  data: UserUpdate
): Promise<UserResponse> {
  const response = await api.patch<UserResponse>(
    "/users/profile",
    data
  );

  return response.data;
}

export async function logoutUser(): Promise<void> {
  try {
    await api.post("/auth/logout");
  } finally {
    clearCsrfToken();
  }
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
    {
      token,
      new_password: newPassword,
    }
  );

  return response.data;
}

export async function verifyEmail(
  token: string
): Promise<{ message: string }> {
  const response = await api.get<{ message: string }>(
    "/auth/verify-email",
    {
      params: { token },
    }
  );

  return response.data;
}

export async function resendVerificationEmail(
  email: string
): Promise<string> {
  const response = await api.post<{ message: string }>(
    "/auth/resend-verification",
    { email }
  );

  return response.data.message;
}

export async function updateMyProfile(
  data: UserUpdate
): Promise<UserResponse> {
  const response = await api.patch<UserResponse>(
    "/users/me",
    data
  );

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

export async function sendMyVerificationEmail(): Promise<{
  message: string;
}> {
  const response = await api.post<{ message: string }>(
    "/users/me/send-verification"
  );

  return response.data;
}

// Cookie-based refresh

export async function refreshAccessToken(): Promise<CookieRefreshResponse> {
  const response = await api.post<CookieRefreshResponse>(
    "/auth/refresh",
    undefined
  );

  if (response.data.csrf_token) {
    saveCsrfToken(response.data.csrf_token);
  }

  return response.data;
}
