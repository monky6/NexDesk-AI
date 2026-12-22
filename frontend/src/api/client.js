import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "";

/**
 * Shared Axios instance configured with:
 * - baseURL pointing to FastAPI backend (empty in dev to use Vite proxy)
 * - Automatic JWT Bearer header injection on every request
 * - Centralized 401 handling when tokens expire
 */
const api = axios.create({
  baseURL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("nexdesk_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const isAuthRoute = error.config?.url?.includes("/api/auth/login") ||
      error.config?.url?.includes("/api/auth/register");

    if (error.response?.status === 401 && !isAuthRoute) {
      localStorage.removeItem("nexdesk_token");
      localStorage.removeItem("nexdesk_user");
      if (window.location.pathname !== "/login" && window.location.pathname !== "/") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export function getErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  if (error?.message) return error.message;
  return fallback;
}

export default api;
