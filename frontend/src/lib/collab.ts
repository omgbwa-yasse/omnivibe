import "server-only";

import { request } from "./api";

/** Collaboration on any record (core): messages, followers, planned activities, attachments. */
export type ThreadMessage = { id: number; kind: "comment" | "note"; body: string; at: string; author: string | null };
export type ThreadActivity = {
  id: number;
  kind: "todo" | "call" | "meeting" | "email" | "upload";
  summary: string;
  note: string;
  due_date: string;
  assignee: string | null;
  assignee_id: number;
  late: boolean;
  today: boolean;
  done_at: string | null;
  feedback: string;
  res_model?: string;
  res_id?: number;
  endpoint?: string;
};
export type ThreadAttachment = {
  id: number;
  name: string;
  size: number;
  mime: string;
  at: string;
  by: string | null;
  by_id: number | null;
};
export type Thread = {
  messages: ThreadMessage[];
  followers: { id: number; name: string | null }[];
  following: boolean;
  activities: ThreadActivity[];
  done: ThreadActivity[];
  attachments: ThreadAttachment[];
};

export const thread = (endpoint: string, id: string) =>
  request<Thread>("GET", `/${endpoint}/${encodeURIComponent(id)}/thread`);

export const myActivities = (entityId?: number) =>
  request<{ data: ThreadActivity[] }>("GET", `/me/activities${entityId ? `?entity=${entityId}` : ""}`).then(
    (r) => r.data,
  );
