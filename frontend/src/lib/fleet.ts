import "server-only";

import { request } from "./api";

/** Module 36 Livraisons et flotte — rows of modules/fleet/api/serializers.py. */
export type List<T> = { data: T[]; total: number };
export type VehicleStatus = "available" | "unavailable" | "retired";
export type DeliveryStatus = "pending" | "planned" | "out" | "delivered" | "failed" | "cancelled";
export type RoundStatus = "planned" | "in_progress" | "completed" | "cancelled";

export const ENERGIES = ["diesel", "petrol", "electric", "hybrid", "gas", "other"] as const;
export const EXPENSES = ["toll", "parking", "repair", "wash", "fine", "other"] as const;
export const INCIDENTS = ["accident", "breakdown", "theft", "fine"] as const;
export const SEVERITIES = ["minor", "major", "severe"] as const;
export const LIABILITIES = ["unknown", "ours", "third_party"] as const;
export const REASONS = ["absent", "address", "refused", "damaged", "other"] as const;

export type Ref = { id: number; code: string; label: string; labels: Record<string, string>; is_active: boolean };
export type DriverRow = {
  id: string;
  user_id: number;
  name: string;
  licence_number: string;
  licence_categories: string[];
  licence_expires_on: string | null;
  licence_expired: boolean;
  phone: string;
  is_active: boolean;
};
export type FleetRefs = {
  vehicle_types: (Ref & { licence_category: string; capacity_kg: number | null; capacity_m3: string | null })[];
  document_types: (Ref & { mandatory: boolean })[];
  zones: (Ref & { fee: string | null; fee_per_kg: string | null })[];
  drivers: DriverRow[];
  rights: Record<"view" | "drive" | "dispatch" | "manage" | "report" | "admin", boolean>;
  require_signature: boolean;
  max_attempts: number;
  tracking: boolean;
};

export type VehicleRow = {
  id: string;
  entity_id: number;
  plate: string;
  type_id: number;
  type_label: string;
  make: string;
  model: string;
  status: VehicleStatus;
  status_reason: string;
  odometer: number;
  unit_name: string | null;
  default_driver: string | null;
  document_problems: string[];
};
export type VehicleDetail = VehicleRow & {
  year: number | null;
  vin: string;
  energy: string;
  capacity_kg: number | null;
  capacity_m3: string | null;
  effective_capacity_kg: number | null;
  effective_capacity_m3: string | null;
  reference_consumption: string | null;
  default_driver_id: string | null;
  retired_on: string | null;
  documents: {
    id: string;
    type: string;
    mandatory: boolean;
    reference: string;
    issuer: string;
    issued_on: string | null;
    expires_on: string | null;
    expired: boolean;
  }[];
  services: {
    id: string;
    label: string;
    interval_km: number | null;
    interval_months: number | null;
    last_done_on: string | null;
    last_done_km: number | null;
    next_due_km: number | null;
    next_due_on: string | null;
    due: boolean;
  }[];
  fuel: {
    id: string;
    on: string;
    litres: string;
    amount: string;
    odometer: number;
    full_tank: boolean;
    consumption: string | null;
    anomaly: boolean;
    station: string;
  }[];
  expenses: { id: string; on: string; kind: string; amount: string; label: string }[];
  incidents: {
    id: string;
    at: string;
    kind: string;
    severity: string;
    liability: string;
    description: string;
    cost: string | null;
    status: "open" | "closed";
    driver: string | null;
    closing_note: string;
  }[];
  allowed_actions: string[];
};

export type DeliveryRow = {
  id: string;
  entity_id: number;
  number: string;
  recipient_name: string;
  address: string;
  zone: string | null;
  planned_on: string;
  window: string;
  packages: number;
  weight_kg: string;
  volume_m3: string;
  status: DeliveryStatus;
  round_id: string | null;
  round_number: string | null;
  sequence: number;
  attempts: number;
  origin: string;
};
export type DeliveryDetail = DeliveryRow & {
  recipient_phone: string;
  zone_id: number | null;
  instructions: string;
  tracking_code: string;
  delivered_at: string | null;
  received_by: string;
  signature_image: string;
  proof_hash: string;
  failure_reason: string;
  failure_note: string;
  events: { at: string; actor: string | null; status: string; text: string }[];
  allowed_actions: string[];
};
export type RoundRow = {
  id: string;
  entity_id: number;
  number: string;
  date: string;
  status: RoundStatus;
  vehicle_id: string;
  plate: string;
  driver_id: string;
  driver: string;
  start_km: number | null;
  end_km: number | null;
  deliveries: number;
  delivered: number;
  failed: number;
};
export type RoundDetail = RoundRow & {
  notes: string;
  weight_kg: string;
  volume_m3: string;
  capacity_kg: number | null;
  capacity_m3: string | null;
  vehicle_odometer: number;
  stops: DeliveryDetail[];
  allowed_actions: string[];
};

export const STATUS_TONE = {
  available: "success",
  unavailable: "warning",
  retired: "neutral",
  pending: "neutral",
  planned: "info",
  out: "warning",
  delivered: "success",
  failed: "danger",
  cancelled: "neutral",
  in_progress: "warning",
  completed: "success",
} as const;

const q = (o: Record<string, string | number | undefined>) =>
  new URLSearchParams(Object.entries(o).filter(([, v]) => v !== undefined && v !== "") as [string, string][]);

export const fleetRefs = (entity: number) => request<FleetRefs>("GET", `/fleet/references?entity=${entity}`);
export const vehicles = (entity: number, status?: string) =>
  request<List<VehicleRow>>("GET", `/fleet/vehicles?${q({ entity, status })}`);
export const vehicle = (id: string) => request<VehicleDetail>("GET", `/fleet/vehicles/${id}`);
export const deliveries = (entity: number, state?: string, date?: string) =>
  request<List<DeliveryRow>>("GET", `/fleet/deliveries?${q({ entity, state, date })}`);
export const delivery = (id: string) => request<DeliveryDetail>("GET", `/fleet/deliveries/${id}`);
export const rounds = (entity: number, date?: string) =>
  request<List<RoundRow>>("GET", `/fleet/rounds?${q({ entity, date })}`);
export const fleetRound = (id: string) => request<RoundDetail>("GET", `/fleet/rounds/${id}`);
export const myRounds = (entity: number) => request<RoundDetail[]>("GET", `/fleet/my?entity=${entity}`);
export const fleetReport = <T>(
  code: "costs" | "deliveries" | "compliance" | "rounds",
  entity: number,
  start = "",
  end = "",
) => request<T>("GET", `/fleet/reports/${code}?${q({ entity, start, end })}`);

// ── Add-ons: fleet_gps, fleet_billing ────────────────────────────────────────────────────
export type LastPosition = {
  vehicle_id: string;
  plate: string;
  at: string;
  latitude: string;
  longitude: string;
  speed_kmh: string | null;
  status: string;
};
export type BillingPending = {
  mode: "off" | "each" | "grouped";
  data: { id: string; number: string; contact_id: number; customer: string; delivered_at: string; fee: string }[];
};
export const lastPositions = (entity: number) =>
  request<{ data: LastPosition[] }>("GET", `/fleet/positions?entity=${entity}`);
export const billingPending = (entity: number) => request<BillingPending>("GET", `/fleet/billing?entity=${entity}`);
/** OpenStreetMap link of a point (no tracking script, no API key). */
export const osmLink = (lat: string | number, lng: string | number) =>
  `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lng}#map=16/${lat}/${lng}`;
