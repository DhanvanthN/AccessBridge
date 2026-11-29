import { apiFetch } from "./client";
import type { TokenResponse, UserPublic } from "../types/api";

export function register(email: string, password: string) {
  return apiFetch<UserPublic>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function login(email: string, password: string) {
  return apiFetch<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function logout() {
  return apiFetch<{ message: string }>("/auth/logout", { method: "POST" });
}

export function getMe() {
  return apiFetch<UserPublic>("/auth/me");
}