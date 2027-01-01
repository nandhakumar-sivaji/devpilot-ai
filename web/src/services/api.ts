import type { ApiErrorBody } from "@/types/api";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const ORG_KEY = "devpilot-workspace";

/** The chosen workspace id. The API checks membership, so this is only a preference. */
export const workspacePreference = {
  get: () => (typeof window === "undefined" ? null : window.localStorage.getItem(ORG_KEY)),
  set: (id: string) => window.localStorage.setItem(ORG_KEY, id),
  clear: () => window.localStorage.removeItem(ORG_KEY),
};

export function hasSessionHint(): boolean {
  return typeof document !== "undefined" && /(?:^|; )dp_csrf=/.test(document.cookie);
}

function csrfToken(): string {
  return document.cookie.match(/(?:^|; )dp_csrf=([^;]*)/)?.[1] ?? "";
}

type Options = {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
};

async function send(path: string, { method = "GET", body, signal }: Options): Promise<Response> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (method !== "GET") headers["X-CSRF-Token"] = csrfToken();
  const organization = workspacePreference.get();
  if (organization) headers["X-Organization-Id"] = organization;
  try {
    return await fetch(`/api/v1${path}`, {
      method,
      headers,
      signal,
      credentials: "same-origin",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(
      "The server could not be reached. Check your connection.",
      0,
      "network_error",
    );
  }
}

let refreshing: Promise<boolean> | null = null;

/** Many requests can fail at once when the access cookie expires. They share one refresh. */
function refreshSession(): Promise<boolean> {
  refreshing ??= send("/auth/refresh", { method: "POST" })
    .then((response) => response.ok)
    .catch(() => false)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

const NO_REFRESH = ["/auth/login", "/auth/register", "/auth/refresh", "/auth/logout"];

export async function api<T>(path: string, options: Options = {}): Promise<T> {
  let response = await send(path, options);
  if (response.status === 401 && !NO_REFRESH.includes(path) && hasSessionHint()) {
    if (await refreshSession()) response = await send(path, options);
  }
  if (response.status === 204) return undefined as T;
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const error = (data as ApiErrorBody | null)?.error;
    const fields = Object.fromEntries((error?.details ?? []).map((d) => [d.field, d.message]));
    throw new ApiError(
      error?.message ?? "The server is not responding. Try again shortly.",
      response.status,
      error?.code ?? "unknown",
      fields,
    );
  }
  return data as T;
}

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : "Something went wrong. Please try again.";
}
