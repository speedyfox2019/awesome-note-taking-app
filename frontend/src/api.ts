import { clearSession, getToken } from "./session";
import type {
  ApiErrorBody,
  DirectoryUser,
  GroupDetail,
  GroupSummary,
  NoteDetail,
  NoteSummary,
  SessionUser,
  ShareSet,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  code: string;
  current?: NoteDetail;

  constructor(status: number, code: string, message: string, current?: NoteDetail) {
    super(message);
    this.status = status;
    this.code = code;
    this.current = current;
  }
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  auth?: boolean;
  headers?: Record<string, string>;
};

async function request<T>(path: string, options: RequestOptions = {}): Promise<{ data: T; headers: Headers; status: number }> {
  const headers: Record<string, string> = { ...(options.headers || {}) };
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (options.auth !== false) {
    const token = getToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method || "GET",
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });

  if (response.status === 204) {
    return { data: undefined as T, headers: response.headers, status: 204 };
  }

  const text = await response.text();
  const payload = text ? (JSON.parse(text) as T | ApiErrorBody) : null;

  if (!response.ok) {
    const errorBody = payload as ApiErrorBody | null;
    if (response.status === 401 && options.auth !== false) {
      clearSession();
    }
    throw new ApiError(
      response.status,
      errorBody?.error?.code || "http_error",
      errorBody?.error?.message || `Request failed with ${response.status}`,
      errorBody?.current,
    );
  }

  return { data: payload as T, headers: response.headers, status: response.status };
}

export async function createSession(username: string, password: string) {
  const result = await request<{
    id: string;
    token: string;
    expires_at: string;
    user: SessionUser;
  }>("/api/sessions", {
    method: "POST",
    body: { username, password },
    auth: false,
  });
  return result.data;
}

export async function readCurrentSession() {
  const result = await request<{ id: string; expires_at: string; user: SessionUser }>(
    "/api/sessions/current",
  );
  return result.data;
}

export async function deleteCurrentSession() {
  await request<void>("/api/sessions/current", { method: "DELETE" });
}

export async function listUsers() {
  const result = await request<{ items: DirectoryUser[] }>("/api/users");
  return result.data.items;
}

export async function createUser(username: string, password: string, role: string) {
  const result = await request<DirectoryUser>("/api/users", {
    method: "POST",
    body: { username, password, role },
  });
  return result.data;
}

export async function listGroups() {
  const result = await request<{ items: GroupSummary[] }>("/api/groups");
  return result.data.items;
}

export async function createGroup(name: string) {
  const result = await request<GroupSummary>("/api/groups", {
    method: "POST",
    body: { name },
  });
  return result.data;
}

export async function readGroup(groupId: string) {
  const result = await request<GroupDetail>(`/api/groups/${groupId}`);
  return result.data;
}

export async function putMembership(groupId: string, userId: string) {
  const result = await request(`/api/groups/${groupId}/memberships/${userId}`, {
    method: "PUT",
    body: {},
  });
  return result.data;
}

export async function deleteMembership(groupId: string, userId: string) {
  await request<void>(`/api/groups/${groupId}/memberships/${userId}`, { method: "DELETE" });
}

export async function listNotes(scope: "owned" | "shared") {
  const result = await request<{ items: NoteSummary[] }>(`/api/notes?scope=${scope}`);
  return result.data.items;
}

export async function createNote(title: string, body: string) {
  const result = await request<NoteDetail>("/api/notes", {
    method: "POST",
    body: { title, body },
  });
  return { note: result.data, etag: result.headers.get("ETag") };
}

export async function readNote(noteId: string) {
  const result = await request<NoteDetail>(`/api/notes/${noteId}`);
  return { note: result.data, etag: result.headers.get("ETag") };
}

export async function replaceNote(noteId: string, title: string, body: string, version: number) {
  const result = await request<NoteDetail>(`/api/notes/${noteId}`, {
    method: "PUT",
    body: { title, body },
    headers: { "If-Match": `"${version}"` },
  });
  return { note: result.data, etag: result.headers.get("ETag") };
}

export async function replaceShares(noteId: string, userIds: string[], companyWide: boolean) {
  const result = await request<ShareSet>(`/api/notes/${noteId}/shares`, {
    method: "PUT",
    body: { user_ids: userIds, company_wide: companyWide },
  });
  return result.data;
}

export async function deleteShare(noteId: string, userId: string) {
  await request<void>(`/api/notes/${noteId}/shares/${userId}`, { method: "DELETE" });
}

export function versionFromEtag(etag: string | null, fallback: number): number {
  if (!etag) {
    return fallback;
  }
  const raw = etag.replace(/"/g, "");
  const parsed = Number(raw);
  return Number.isFinite(parsed) ? parsed : fallback;
}
