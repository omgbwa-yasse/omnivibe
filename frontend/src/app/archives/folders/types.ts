import type { MetaField } from "../metadata-inputs";

export type FolderRow = {
  id: string;
  reference: string;
  title: string;
  status: "open" | "closed";
  type_id: number | null;
  type_name: string | null;
  node_id: number;
  node_label: string;
  parent_id: string | null;
  producer_id?: number | null;
  producer_name?: string | null;
  documents_count: number | null;
  metadata: Record<string, unknown>;
  created_at: string;
  entity_id: number;
};
export type FolderDetail = FolderRow & {
  fields: MetaField[];
  documents: { id: string; title: string; status: string; type_name: string | null; mime: string | null }[];
  children: FolderRow[];
  accepted_type_ids: number[];
};
export type TypeRow = {
  id: number;
  kind: "folder" | "document";
  name: string;
  code_prefix: string;
  is_active: boolean;
};
