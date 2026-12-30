export { cn } from "cn"
import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";

// Shared Axios client used by the auth and domain services.
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL;
if (!API_BASE_URL) {
  throw new Error("NEXT_PUBLIC_API_URL is not defined in environment variables");
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,  // Sends HttpOnly cookies with every request
  headers: {
    "Content-Type": "application/json",
    "X-Requested-With": "XMLHttpRequest",
  },
});

let isRefreshing = false;
let failedQueue: Array<{
  resolve: (value?: unknown) => void;
  reject: (reason?: unknown) => void;
}> = [];
const processQueue = (error: AxiosError | null) => {
  failedQueue.forEach((promise) => {
    if (error) {
      promise.reject(error);
    } else {
      promise.resolve();
    }
  });
  failedQueue = [];
};

// Handle expired sessions without navigating from this utility.
const notifySessionExpired = () => {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("session-expired"));
  }
};

const getCsrfToken = () => {
  if (typeof document === "undefined") return undefined;

  const csrfCookie = document.cookie
    .split(";")
    .map((cookie) => cookie.trim())
    .find((cookie) => cookie.startsWith("csrf_token="));

  return csrfCookie?.slice("csrf_token=".length);
};

// Cookie-authenticated write requests must include the matching CSRF token.
api.interceptors.request.use((config) => {
  const method = config.method?.toLowerCase();
  const isWriteRequest = ["post", "put", "patch", "delete"].includes(method ?? "");
  const csrfToken = isWriteRequest ? getCsrfToken() : undefined;

  if (csrfToken) {
    config.headers.set("X-CSRF-Token", csrfToken);
  }

  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    // Do not attempt refresh on auth endpoints to avoid infinite loops
    const isAuthEndpoint = originalRequest.url?.includes("/auth/login") ||
                           originalRequest.url?.includes("/auth/refresh");
    if (error.response?.status === 401 && !originalRequest._retry && !isAuthEndpoint) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        })
          .then(() => api(originalRequest))
          .catch((err) => Promise.reject(err));
      }
      originalRequest._retry = true;
      isRefreshing = true;
      try {
        const csrfToken = getCsrfToken();
        await api.post("/auth/refresh", undefined, {
          headers: csrfToken ? { "X-CSRF-Token": csrfToken } : {},
        });
        processQueue(null);
        return api(originalRequest);
      } catch (refreshError) {
        processQueue(refreshError as AxiosError);
        notifySessionExpired();

        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }
    return Promise.reject(error);
  }
);
