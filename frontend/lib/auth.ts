import {
  AUTH_STORAGE_KEY,
  LEGACY_AUTH_STORAGE_KEY,
  apiFetch,
} from "./api";
import { useSyncExternalStore } from "react";

export type UserRole = "customer" | "business_owner";

export interface AuthUser {
  id: number;
  email: string;
  role: UserRole;
}

export interface AuthSession {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export interface RegisteredUser {
  id: number;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export async function requestPasswordReset(email: string): Promise<{ message: string }> {
  return apiFetch<{ message: string }>("/api/v1/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export async function resetPassword(
  email: string,
  otp: string,
  newPassword: string
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>("/api/v1/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({
      email,
      otp,
      new_password: newPassword,
    }),
  });
}

const AUTH_EVENT = "krowdly-auth-changed";
const LEGACY_AUTH_EVENT = "crowdcheck-auth-changed";
let cachedSession: AuthSession | null | undefined;

function readStoredSession(): AuthSession | null {
  if (typeof window === "undefined") {
    return null;
  }

  const value =
    window.localStorage.getItem(AUTH_STORAGE_KEY) ??
    window.localStorage.getItem(LEGACY_AUTH_STORAGE_KEY);

  if (!value) {
    return null;
  }

  try {
    return JSON.parse(value) as AuthSession;
  } catch {
    return null;
  }
}

export async function registerUser(
  role: UserRole,
  email: string,
  password: string
): Promise<RegisteredUser> {
  const endpoint =
    role === "business_owner"
      ? "/api/v1/auth/register/owner"
      : "/api/v1/auth/register/customer";

  return apiFetch<RegisteredUser>(endpoint, {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function loginUser(
  email: string,
  password: string
): Promise<AuthSession> {
  const form = new URLSearchParams({
    username: email,
    password,
  });

  return apiFetch<AuthSession>("/api/v1/auth/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: form.toString(),
  });
}

export async function deleteAccount(): Promise<void> {
  await apiFetch<void>("/api/v1/auth/me", {
    method: "DELETE",
  });
}

export function saveSession(session: AuthSession) {
  if (typeof window === "undefined") {
    return;
  }

  cachedSession = session;
  window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(session));
  window.dispatchEvent(new Event(AUTH_EVENT));
}

export function clearSession() {
  if (typeof window === "undefined") {
    return;
  }

  cachedSession = null;
  window.localStorage.removeItem(AUTH_STORAGE_KEY);
  window.localStorage.removeItem(LEGACY_AUTH_STORAGE_KEY);
  window.dispatchEvent(new Event(LEGACY_AUTH_EVENT));
  window.dispatchEvent(new Event(AUTH_EVENT));
}

export function getStoredSession(): AuthSession | null {
  if (typeof window === "undefined") {
    return null;
  }

  if (cachedSession === undefined) {
    cachedSession = readStoredSession();
  }

  return cachedSession;
}

function subscribeToAuth(listener: () => void) {
  if (typeof window === "undefined") {
    return () => undefined;
  }

  const handleChange = () => {
    cachedSession = readStoredSession();
    listener();
  };

  window.addEventListener("storage", handleChange);
  window.addEventListener(AUTH_EVENT, handleChange);
  window.addEventListener(LEGACY_AUTH_EVENT, handleChange);

  return () => {
    window.removeEventListener("storage", handleChange);
    window.removeEventListener(AUTH_EVENT, handleChange);
    window.removeEventListener(LEGACY_AUTH_EVENT, handleChange);
  };
}

function getServerSession() {
  return null;
}

export function useAuthSession() {
  return useSyncExternalStore(
    subscribeToAuth,
    getStoredSession,
    getServerSession
  );
}
