/**
 * API client for communicating with the FastAPI backend.
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

interface RequestOptions {
  method?: string;
  body?: unknown;
  token?: string;
}

class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
    this.name = "ApiError";
  }
}

async function request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, token } = options;

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ detail: "Unknown error" }));
    throw new ApiError(response.status, errorData.detail || "Request failed");
  }

  return response.json();
}

// Auth API
export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
  organization_name?: string;
  organization_slug?: string;
  invite_code?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserResponse {
  id: string;
  email: string;
  full_name: string;
  role: "admin" | "supervisor" | "operator";
  is_active: boolean;
  organization_id: string;
  organization_name: string | null;
}

export interface AuthResponse {
  tokens: TokenResponse;
  user: UserResponse;
}

export const authApi = {
  login: (data: LoginPayload) =>
    request<AuthResponse>("/auth/login", { method: "POST", body: data }),

  register: (data: RegisterPayload) =>
    request<AuthResponse>("/auth/register", { method: "POST", body: data }),

  me: (token: string) =>
    request<UserResponse>("/auth/me", { token }),

  refresh: (refreshToken: string) =>
    request<TokenResponse>("/auth/refresh", {
      method: "POST",
      body: { refresh_token: refreshToken },
    }),
};

// Organization API
export interface OrganizationResponse {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export const orgApi = {
  getCurrent: (token: string) =>
    request<OrganizationResponse>("/organizations/current", { token }),

  updateCurrent: (token: string, data: { name?: string; description?: string }) =>
    request<OrganizationResponse>("/organizations/current", {
      method: "PATCH",
      body: data,
      token,
    }),

  listUsers: (token: string) =>
    request<UserResponse[]>("/organizations/current/users", { token }),
};

export { ApiError };
