const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export type User = {
  id: string;
  name: string;
  email: string;
  created_at: string;
};

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: User;
};

export type ApiKey = {
  id: string;
  name: string;
  active: boolean;
  created_at: string;
  revoked_at: string | null;
  raw_key?: string;
};

export type RotateResponse = {
  old_key_id: string;
  new_key_id: string;
  name: string;
  created_at: string;
  raw_key: string;
};

export type AnalyticsOverview = {
  total_requests: number;
  total_errors: number;
  total_rate_limited: number;
  avg_response_ms: number;
};

export type EndpointStats = {
  path: string;
  count: number;
  error_count: number;
  avg_response_ms: number;
};

export type RateLimitedStats = {
  api_key_id: string | null;
  api_key_name: string | null;
  count: number;
};

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  const text = await response.text();
  const data = text ? JSON.parse(text) : null;

  if (!response.ok) {
    const detail = data?.detail || response.statusText || "Request failed";
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data as T;
}

export const api = {
  signup: (body: { name: string; email: string; password: string }) =>
    request<AuthResponse>("/auth/signup", { method: "POST", body: JSON.stringify(body) }),

  login: (body: { email: string; password: string }) =>
    request<AuthResponse>("/auth/login", { method: "POST", body: JSON.stringify(body) }),

  me: (token: string) => request<User>("/auth/me", {}, token),

  listKeys: (token: string) => request<ApiKey[]>("/api-keys", {}, token),

  createKey: (token: string, name: string) =>
    request<ApiKey>("/api-keys", { method: "POST", body: JSON.stringify({ name }) }, token),

  revokeKey: (token: string, id: string) =>
    request<ApiKey>(`/api-keys/${id}/revoke`, { method: "POST" }, token),

  rotateKey: (token: string, id: string) =>
    request<RotateResponse>(`/api-keys/${id}/rotate`, { method: "POST" }, token),

  overview: (token: string, range: string) =>
    request<AnalyticsOverview>(`/analytics/overview?range=${range}`, {}, token),

  endpoints: (token: string, range: string) =>
    request<EndpointStats[]>(`/analytics/endpoints?range=${range}`, {}, token),

  rateLimited: (token: string, range: string) =>
    request<RateLimitedStats[]>(`/analytics/rate-limited?range=${range}`, {}, token),

  protectedHello: async (apiKey: string) => {
    const response = await fetch(`${API_URL}/protected/hello`, {
      headers: { "X-API-Key": apiKey },
    });
    const body = await response.json().catch(() => ({}));
    return {
      status: response.status,
      body,
      headers: {
        limit: response.headers.get("X-RateLimit-Limit"),
        remaining: response.headers.get("X-RateLimit-Remaining"),
        reset: response.headers.get("X-RateLimit-Reset"),
      },
    };
  },

  protectedHeavy: async (apiKey: string) => {
    const response = await fetch(`${API_URL}/protected/heavy`, {
      headers: { "X-API-Key": apiKey },
    });
    const body = await response.json().catch(() => ({}));
    return {
      status: response.status,
      body,
      headers: {
        limit: response.headers.get("X-RateLimit-Limit"),
        remaining: response.headers.get("X-RateLimit-Remaining"),
        reset: response.headers.get("X-RateLimit-Reset"),
      },
    };
  },
};
