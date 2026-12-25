import { request } from "@/lib/api";

/** Module 141 — per-app backups (omni/backup.py, modules/backups). */
export type BackupReport = {
  mode?: "restore" | "copy";
  created?: number;
  updated?: number;
  deleted?: number;
  files?: number;
  missing_files?: number;
  refused?: { table: string; pk: string; reason: string }[];
  unlinked?: { table: string; pk: string; field: string; value: string }[];
  from_version?: string;
  to_version?: string;
  upgrades?: string[];
  dropped_fields?: Record<string, string[]>;
  missing_parts?: string[];
  safety_backup?: number | null;
  source?: {
    entity: { id: number; name: string };
    created_at: string;
    version: string;
    counts: Record<string, number>;
  };
};

export type BackupJob = {
  id: number;
  module: string;
  kind: "backup" | "import";
  status: "pending" | "running" | "ready" | "done" | "failed";
  progress: number;
  automatic: boolean;
  created_at: string;
  finished_at: string | null;
  created_by: string | null;
  error: string;
  counts: Record<string, number>;
  version: string | null;
  files: number | null;
  downloads: { name: string; size: number; sha256: string }[];
  report: BackupReport;
};

export type AppBackups = {
  module: string;
  version: string;
  tables: string[];
  skipped_tables: string[];
  can: { backup: boolean; restore: boolean };
  jobs: BackupJob[];
};

export function appBackups(module: string, entity: number): Promise<AppBackups> {
  return request("GET", `/backups/${module}?entity=${entity}`);
}

export function backupJob(id: number): Promise<BackupJob> {
  return request("GET", `/backups/jobs/${id}`);
}
