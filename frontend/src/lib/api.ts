import { useAuthStore } from "../stores/auth";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface RequestOptions extends RequestInit {
  params?: Record<string, string | number | boolean | undefined>;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { params, headers, ...restOptions } = options;

  // Build URL with query parameters
  let url = `${BASE_URL}${path}`;
  if (params) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined) {
        searchParams.append(key, String(val));
      }
    });
    const queryString = searchParams.toString();
    if (queryString) {
      url += `?${queryString}`;
    }
  }

  // Set up default headers
  const defaultHeaders: Record<string, string> = {};
  if (!(options.body instanceof FormData)) {
    defaultHeaders["Content-Type"] = "application/json";
  }

  // Attach auth token if available
  const token = useAuthStore.getState().token;
  if (token) {
    defaultHeaders["Authorization"] = `Bearer ${token}`;
  }

  const mergedHeaders = {
    ...defaultHeaders,
    ...headers,
  };

  const response = await fetch(url, {
    ...restOptions,
    headers: mergedHeaders,
  });

  if (response.status === 401) {
    // Attempt token refresh
    try {
      const refreshed = await attemptTokenRefresh();
      if (refreshed) {
        // Retry original request with new token
        const newToken = useAuthStore.getState().token;
        const retryHeaders = {
          ...mergedHeaders,
          "Authorization": `Bearer ${newToken}`,
        };
        const retryResponse = await fetch(url, {
          ...restOptions,
          headers: retryHeaders,
        });
        if (retryResponse.ok) {
          return retryResponse.json() as Promise<T>;
        }
      }
    } catch {
      // Clear auth if refresh fails
      useAuthStore.getState().clearAuth();
    }
    useAuthStore.getState().clearAuth();
    throw new Error("Unauthorized");
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || errorData.message || `Request failed with status ${response.status}`);
  }

  return response.json() as Promise<T>;
}

async function attemptTokenRefresh(): Promise<boolean> {
  const refreshToken = useAuthStore.getState().refreshToken;
  if (!refreshToken) return false;

  const res = await fetch(`${BASE_URL}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });

  if (res.ok) {
    const data = await res.json();
    const user = useAuthStore.getState().user;
    if (user) {
      useAuthStore.getState().setAuth(user, data.access_token, data.refresh_token);
      return true;
    }
  }
  return false;
}

export const api = {
  // Auth
  register: (body: any) => request<any>("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body: any) => request<any>("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  getProfile: () => request<any>("/auth/me"),
  updateProfile: (body: any) => request<any>("/auth/me", { method: "PUT", body: JSON.stringify(body) }),
  createApiKey: (body: any) => request<any>("/auth/api-keys", { method: "POST", body: JSON.stringify(body) }),

  // Analyses
  createAnalysis: (body: any) => request<any>("/analyses", { method: "POST", body: JSON.stringify(body) }),
  listAnalyses: (params: any) => request<any>("/analyses", { method: "GET", params }),
  getAnalysis: (id: string) => request<any>(`/analyses/${id}`),
  deleteAnalysis: (id: string) => request<any>(`/analyses/${id}`, { method: "DELETE" }),
  toggleFavorite: (id: string) => request<any>(`/analyses/${id}/favorite`, { method: "POST" }),

  // Chat
  createChat: (body: any) => request<any>("/chats", { method: "POST", body: JSON.stringify(body) }),
  listChats: () => request<any>("/chats"),
  getChat: (id: string) => request<any>(`/chats/${id}`),
  sendMessage: (chatId: string, body: any) => request<any>(`/chats/${chatId}/messages`, { method: "POST", body: JSON.stringify(body) }),
  deleteChat: (chatId: string) => request<any>(`/chats/${chatId}`, { method: "DELETE" }),

  // Topology
  generateTopology: () => request<any>("/topology/generate", { method: "POST" }),

  // Config Diff
  compareConfigs: (body: any) => request<any>("/config-diff", { method: "POST", body: JSON.stringify(body) }),

  // Uploads
  uploadFile: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<any>("/uploads", {
      method: "POST",
      body: formData,
    });
  },

  // Dashboard stats
  getDashboardStats: () => request<any>("/dashboard/stats"),
  getSystemHealth: () => request<any>("/dashboard/health"),
};
