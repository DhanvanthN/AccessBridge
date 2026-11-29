import type { ApiErrorBody } from "../types/api";
import { getStoredToken, clearStoredToken } from "../auth/token";

const API_PREFIX = "/api/v1";

function apiOrigin(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (configured && configured.trim().length > 0) {
    return configured.replace(/\/$/, "");
  }
  return "";
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function parseDetail(body: ApiErrorBody | undefined, fallback: string): string {
  if (!body?.detail) return fallback;
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail) && body.detail[0]?.msg) return String(body.detail[0].msg);
  return fallback;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const token = getStoredToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let response: Response;
  try {
    response = await fetch(`${apiOrigin()}${API_PREFIX}${path}`, {
      ...init,
      headers,
    });
  } catch {
    throw new ApiError("Unable to reach the AccessBridge API. Check that the backend is running.", 0);
  }

  if (response.status === 401) {
    const hadToken = Boolean(token);
    if (hadToken) {
      clearStoredToken();
      throw new ApiError("Your session expired. Please sign in again.", 401);
    }
    let body: ApiErrorBody | undefined;
    try {
      body = (await response.json()) as ApiErrorBody;
    } catch {
      body = undefined;
    }
    throw new ApiError(parseDetail(body, "Not authenticated"), 401);
  }

  if (!response.ok) {
    let body: ApiErrorBody | undefined;
    try {
      body = (await response.json()) as ApiErrorBody;
    } catch {
      body = undefined;
    }
    throw new ApiError(parseDetail(body, `Request failed (${response.status})`), response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function apiFetchBlob(path: string): Promise<Blob> {
  const headers = new Headers();
  const token = getStoredToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  let response: Response;
  try {
    response = await fetch(`${apiOrigin()}${API_PREFIX}${path}`, { headers });
  } catch {
    throw new ApiError("Unable to reach the AccessBridge API. Check that the backend is running.", 0);
  }
  if (response.status === 401) {
    clearStoredToken();
    throw new ApiError("Your session expired. Please sign in again.", 401);
  }
  if (!response.ok) {
    throw new ApiError(`Request failed (${response.status})`, response.status);
  }
  return response.blob();
}