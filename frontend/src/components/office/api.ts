/** Calls to the office relay (`/office/api/…`) with one readable error message. */
export class OfficeError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

export function messageOf(body: unknown, fallback: string): string {
  const b = (body ?? {}) as { message?: string; errors?: Record<string, string[]> };
  const first = b.errors ? Object.values(b.errors).flat()[0] : undefined;
  return (first ?? b.message ?? fallback).replace(/^\[\w+\]\s*/, "");
}

/** Download a file served by a relay without leaving the page. */
export function saveFile(url: string) {
  const a = document.createElement("a");
  a.href = url;
  a.download = "";
  a.click();
}

export async function call<T>(method: string, path: string, body?: unknown, init: RequestInit = {}): Promise<T> {
  const form = body instanceof FormData;
  let res: Response;
  try {
    res = await fetch(`/office/api/${path}`, {
      method,
      headers: form || body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : form ? body : JSON.stringify(body),
      ...init,
    });
  } catch {
    throw new OfficeError("", 0);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new OfficeError(messageOf(data, String(res.status)), res.status);
  return data as T;
}
