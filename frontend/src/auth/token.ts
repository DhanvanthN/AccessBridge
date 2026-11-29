const TOKEN_KEY = "accessbridge.access_token";

function storage(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function getStoredToken(): string | null {
  return storage()?.getItem(TOKEN_KEY) ?? null;
}

export function setStoredToken(token: string): void {
  storage()?.setItem(TOKEN_KEY, token);
}

export function clearStoredToken(): void {
  storage()?.removeItem(TOKEN_KEY);
}