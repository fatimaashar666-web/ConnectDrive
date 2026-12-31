
import axios, {
  AxiosError,
  InternalAxiosRequestConfig,
} from "axios";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL;

if (!API_BASE_URL) {
  throw new Error("NEXT_PUBLIC_API_URL is not defined in environment variables");
}

const CSRF_STORAGE_KEY = "connectdrive_csrf_token";

interface RetryConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

interface RefreshResponse {
  message?: string;
  csrf_token?: string;
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
    "X-Requested-With": "XMLHttpRequest",
    "X-Auth-Transport": "cookie",
  },
});

// CSRF token management.
// The token is not an authentication token. Access and refresh tokens
// remain in HttpOnly cookies managed by the backend.

export function saveCsrfToken(token: string): void {
  if (typeof window === "undefined") return;

  window.sessionStorage.setItem(CSRF_STORAGE_KEY, token);
}

export function getCsrfToken(): string | null {
  if (typeof window === "undefined") return null;

  return window.sessionStorage.getItem(CSRF_STORAGE_KEY);
}

export function clearCsrfToken(): void {
  if (typeof window === "undefined") return;

  window.sessionStorage.removeItem(CSRF_STORAGE_KEY);
}

// Refresh queue prevents multiple simultaneous refresh requests.

let isRefreshing = false;

let failedQueue: Array<{
  resolve: () => void;
  reject: (error: unknown) => void;
}> = [];

function processQueue(error: unknown = null): void {
  failedQueue.forEach((promise) => {
    if (error) {
      promise.reject(error);
    } else {
      promise.resolve();
    }
  });

  failedQueue = [];
}

function notifySessionExpired(): void {
  clearCsrfToken();

  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("session-expired"));
  }
}

// Attach CSRF token to every unsafe request.

api.interceptors.request.use((config) => {
  const method = config.method?.toLowerCase();

  const isWriteRequest = [
    "post",
    "put",
    "patch",
    "delete",
  ].includes(method ?? "");

  if (isWriteRequest) {
    const csrfToken = getCsrfToken();

    if (csrfToken) {
      config.headers.set("X-CSRF-Token", csrfToken);
    }
  }

  return config;
});

// Handle expired access tokens.

api.interceptors.response.use(
  (response) => response,

  async (error: AxiosError) => {
    const originalRequest = error.config as RetryConfig | undefined;

    if (!originalRequest || error.response?.status !== 401) {
      return Promise.reject(error);
    }

    const requestUrl = originalRequest.url ?? "";

    // Never try to refresh when login, registration, or refresh itself fails.
    const isAuthRequest = [
      "/auth/login",
      "/auth/register",
      "/auth/refresh",
    ].some((path) => requestUrl.includes(path));

    if (isAuthRequest || originalRequest._retry) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    if (isRefreshing) {
      return new Promise<void>((resolve, reject) => {
        failedQueue.push({ resolve, reject });
      }).then(() => api(originalRequest));
    }

    isRefreshing = true;

    try {
      const csrfToken = getCsrfToken();

      const refreshResponse = await api.post<RefreshResponse>(
        "/auth/refresh",
        undefined,
        {
          headers: csrfToken
            ? { "X-CSRF-Token": csrfToken }
            : {},
        }
      );

      if (refreshResponse.data.csrf_token) {
        saveCsrfToken(refreshResponse.data.csrf_token);
      }

      processQueue();

      return api(originalRequest);
    } catch (refreshError) {
      processQueue(refreshError);
      notifySessionExpired();

      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  }
);
