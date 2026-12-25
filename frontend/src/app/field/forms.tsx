"use client";

import { startTransition, useActionState, useRef, useState } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import { completionBody, enqueue, isOffline } from "@/lib/field-offline";

import {
  completeIntervention,
  customerSiteOptions,
  fieldStep,
  requestIntervention,
  saveSite,
  saveTechnician,
  saveType,
  scheduleIntervention,
} from "./actions";

type Opt = { value: string | number; label: string };
type Point = { key: string; label: string; kind: "bool" | "text" | "number"; required: boolean };

function useForm(fn: (s: FormState, f: FormData) => Promise<FormState>) {
  const [state, action, pending] = useActionState<FormState, FormData>(fn, {});
  return { state, action, pending, err: (f: string) => fieldError(state, f) };
}

function Hidden({ values }: { values: Record<string, string | number> }) {
  return (
    <>
      {Object.entries(values).map(([k, v]) => (
        <input key={k} type="hidden" name={k} value={v} />
      ))}
    </>
  );
}

/** Offset of the browser, e.g. +01:00, so that 09:00 means 09:00 where the dispatcher is. */
function browserOffset(): string {
  const m = -new Date().getTimezoneOffset();
  const abs = Math.abs(m);
  return `${m >= 0 ? "+" : "-"}${String(Math.floor(abs / 60)).padStart(2, "0")}:${String(abs % 60).padStart(2, "0")}`;
}

/** A01 — customer, site (existing or new), type, subject, priority, wanted date. */
export function RequestForm({ entityId, customers, types }: { entityId: number; customers: Opt[]; types: Opt[] }) {
  const { t } = useT();
  const f = useForm(requestIntervention);
  const [customer, setCustomer] = useState("");
  const [siteList, setSiteList] = useState<{ id: string; name: string; city: string }[]>([]);
  const [site, setSite] = useState("");
  const pick = (value: string) => {
    setCustomer(value);
    setSite("");
    customerSiteOptions(entityId, value).then((rows) => {
      setSiteList(rows);
      setSite(rows[0]?.id ?? "");
    });
  };
  const form = (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId }} />
      <Select
        name="customer_id"
        required
        label={t("field.form.customer")}
        placeholder="—"
        options={customers}
        value={customer}
        onChange={(e) => pick(e.target.value)}
        error={f.err("customer_id")}
        hint={customers.length === 0 ? t("field.form.noCustomer") : undefined}
      />
      {customer && (
        <Select
          name="site_id"
          label={t("field.form.site")}
          options={[
            ...siteList.map((s) => ({ value: s.id, label: s.city ? `${s.name} — ${s.city}` : s.name })),
            { value: "", label: t("field.form.newSite") },
          ]}
          value={site}
          onChange={(e) => setSite(e.target.value)}
          error={f.err("site_id")}
        />
      )}
      {customer && !site && (
        <fieldset className="flex flex-col gap-3 rounded-md border border-line p-3">
          <legend className="px-1 text-sm text-muted">{t("field.form.newSite")}</legend>
          <Field name="site_name" label={t("field.site.name")} hint={t("field.form.siteNameHint")} />
          <Field name="site_address" label={t("field.site.address")} />
          <Field name="site_city" label={t("field.site.city")} />
        </fieldset>
      )}
      <Select
        name="type_id"
        required
        label={t("field.form.type")}
        placeholder="—"
        options={types}
        error={f.err("type_id")}
      />
      <Field name="title" required label={t("field.form.title")} error={f.err("title")} />
      <TextArea name="description" label={t("field.form.description")} />
      <Select
        name="priority"
        label={t("field.form.priority")}
        defaultValue="normal"
        options={(["low", "normal", "high", "urgent"] as const).map((p) => ({
          value: p,
          label: t(`field.priority.${p}`),
        }))}
      />
      <Field name="wanted_by" type="date" label={t("field.form.wantedBy")} error={f.err("wanted_by")} />
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("field.request")}
      </button>
    </ActionForm>
  );
  return form;
}

/** A02/A03 — technician, day, start; the end defaults to the type's duration. */
export function ScheduleForm({
  id,
  technicians,
  day,
  current,
}: {
  id: string;
  technicians: Opt[];
  day: string;
  current?: { technician: number | null; time: string };
}) {
  const { t } = useT();
  const f = useForm(scheduleIntervention);
  const tzRef = useRef<HTMLInputElement>(null);
  return (
    <ActionForm
      action={f.action}
      state={f.state}
      className="flex flex-col gap-3"
      noValidate
      onSubmitCapture={() => {
        if (tzRef.current) tzRef.current.value = browserOffset();
      }}
    >
      <FormAlert state={f.state} />
      <Hidden values={{ id }} />
      <input ref={tzRef} type="hidden" name="tz" defaultValue="" />
      <Select
        picker
        name="technician_id"
        required
        label={t("field.form.technician")}
        placeholder="—"
        options={technicians}
        defaultValue={current?.technician ?? ""}
        error={f.err("technician_id")}
      />
      <div className="grid grid-cols-3 gap-2">
        <Field name="date" type="date" required label={t("field.form.date")} defaultValue={day} />
        <Field
          name="time"
          type="time"
          required
          label={t("field.form.start")}
          defaultValue={current?.time ?? "08:00"}
          error={f.err("start")}
        />
        <Field
          name="end_time"
          type="time"
          label={t("field.form.end")}
          hint={t("field.form.endHint")}
          error={f.err("end")}
        />
      </div>
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("field.schedule")}
      </button>
    </ActionForm>
  );
}

/** A04, A10 — one-click steps. */
export function StepButton({
  id,
  action,
  label,
  primary,
  number = "",
}: {
  id: string;
  action: string;
  label: string;
  primary?: boolean;
  number?: string;
}) {
  const { t } = useT();
  const f = useForm(fieldStep);
  const [queued, setQueued] = useState(false);
  return (
    <ActionForm
      action={f.action}
      state={f.state}
      className="flex flex-col gap-2"
      onSubmitCapture={(e) => {
        if (action === "start-travel" && isOffline()) {
          e.preventDefault();
          enqueue({ id, number, action: "start-travel", body: {} });
          setQueued(true);
        }
      }}
    >
      <FormAlert state={f.state} />
      {queued && <p className="text-sm text-warning-text">{t("field.offline.queued")}</p>}
      <Hidden values={{ id, action }} />
      <button
        type="submit"
        className={`${primary ? "btn-primary" : "btn-secondary"} justify-center`}
        disabled={f.pending}
      >
        {label}
      </button>
    </ActionForm>
  );
}

/** A05 — arrival with the position if the browser gives it (RG09; never required). */
export function ArriveButton({ id, number = "" }: { id: string; number?: string }) {
  const { t } = useT();
  const f = useForm(fieldStep);
  const [queued, setQueued] = useState(false);
  const ref = useRef<HTMLFormElement>(null);
  const [pos, setPos] = useState({ latitude: "", longitude: "" });
  const [locating, setLocating] = useState(false);
  const go = () => {
    if (!navigator.geolocation) {
      ref.current?.requestSubmit();
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (p) => {
        setPos({ latitude: p.coords.latitude.toFixed(6), longitude: p.coords.longitude.toFixed(6) });
        setLocating(false);
        setTimeout(() => ref.current?.requestSubmit(), 0);
      },
      () => {
        setLocating(false);
        ref.current?.requestSubmit();
      },
      { timeout: 8000, maximumAge: 60000 },
    );
  };
  return (
    <form
      ref={ref}
      className="flex flex-col gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        const data = new FormData(e.currentTarget);
        if (isOffline()) {
          enqueue({
            id,
            number,
            action: "arrive",
            body: { latitude: data.get("latitude") || null, longitude: data.get("longitude") || null },
          });
          setQueued(true);
          return;
        }
        startTransition(() => f.action(data));
      }}
    >
      <FormAlert state={f.state} />
      <Hidden values={{ id, action: "arrive", ...pos }} />
      {queued && <p className="text-sm text-warning-text">{t("field.offline.queued")}</p>}
      <button type="button" onClick={go} className="btn-primary justify-center" disabled={f.pending || locating}>
        {locating ? t("field.locating") : t("field.arrive")}
      </button>
      <p className="text-xs text-muted">{t("field.arriveHint")}</p>
    </form>
  );
}

/** A06 — failed visit with a reason. */
export function FailForm({ id, reasons }: { id: string; reasons: Opt[] }) {
  const { t } = useT();
  const f = useForm(fieldStep);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ id, action: "fail-visit" }} />
      <Select
        name="reason_id"
        required
        label={t("field.form.reason")}
        placeholder="—"
        options={reasons}
        error={f.err("reason_id")}
      />
      <TextArea name="comment" label={t("field.form.comment")} />
      <button type="submit" className="btn-secondary justify-center" disabled={f.pending}>
        {t("field.failVisit")}
      </button>
    </ActionForm>
  );
}

/** A10 / A11 — validation (billable) and cancellation. */
export function ValidateForm({ id }: { id: string }) {
  const { t } = useT();
  const f = useForm(fieldStep);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3">
      <FormAlert state={f.state} />
      <Hidden values={{ id, action: "validate" }} />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="billable" defaultChecked /> {t("field.form.billable")}
      </label>
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("field.validate")}
      </button>
    </ActionForm>
  );
}

export function CancelForm({ id }: { id: string }) {
  const { t } = useT();
  const f = useForm(fieldStep);
  return (
    <ActionForm
      action={f.action}
      state={f.state}
      className="flex flex-col gap-3"
      noValidate
      onSubmitCapture={(e) => {
        if (!window.confirm(t("field.cancelConfirm"))) e.preventDefault();
      }}
    >
      <FormAlert state={f.state} />
      <Hidden values={{ id, action: "cancel" }} />
      <Field name="reason" required label={t("field.form.cancelReason")} error={f.err("reason")} />
      <button type="submit" className="btn-secondary justify-center text-danger" disabled={f.pending}>
        {t("field.cancel")}
      </button>
    </ActionForm>
  );
}

/** Finger or mouse signature on a canvas, kept as a PNG data URL in a hidden field. */
function SignaturePad({ onChange }: { onChange: (dataUrl: string) => void }) {
  const { t } = useT();
  const canvas = useRef<HTMLCanvasElement>(null);
  const drawing = useRef(false);
  const point = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    return [
      ((e.clientX - r.left) * e.currentTarget.width) / r.width,
      ((e.clientY - r.top) * e.currentTarget.height) / r.height,
    ];
  };
  const down = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const ctx = e.currentTarget.getContext("2d");
    if (!ctx) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    drawing.current = true;
    ctx.lineWidth = 2.5;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#111827";
    ctx.beginPath();
    const [x, y] = point(e);
    ctx.moveTo(x, y);
  };
  const move = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!drawing.current) return;
    const ctx = e.currentTarget.getContext("2d");
    const [x, y] = point(e);
    ctx?.lineTo(x, y);
    ctx?.stroke();
  };
  const up = () => {
    if (!drawing.current || !canvas.current) return;
    drawing.current = false;
    onChange(canvas.current.toDataURL("image/png"));
  };
  const clear = () => {
    const c = canvas.current;
    c?.getContext("2d")?.clearRect(0, 0, c.width, c.height);
    onChange("");
  };
  return (
    <div className="flex flex-col gap-1">
      <canvas
        ref={canvas}
        width={600}
        height={200}
        aria-label={t("field.form.signature")}
        className="h-40 w-full touch-none rounded-md border border-line bg-white"
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={up}
        onPointerLeave={up}
      />
      <button type="button" onClick={clear} className="btn-secondary self-start">
        {t("field.form.clearSignature")}
      </button>
    </div>
  );
}

/** A07–A09 — report, checklist (RG05), parts, signature or absence (RG04). */
export function CompleteForm({
  id,
  checklist,
  requiresSignature,
  number = "",
  products = [],
}: {
  id: string;
  checklist: Point[];
  requiresSignature: boolean;
  number?: string;
  products?: Opt[];
}) {
  const { t } = useT();
  const f = useForm(completeIntervention);
  const [signature, setSignature] = useState("");
  const [absent, setAbsent] = useState(false);
  const [lines, setLines] = useState(1);
  const [queued, setQueued] = useState(false);
  if (queued) return <p className="text-sm text-warning-text">{t("field.offline.queuedReport")}</p>;
  return (
    <ActionForm
      action={f.action}
      state={f.state}
      className="flex flex-col gap-4"
      noValidate
      onSubmitCapture={(e) => {
        if (!isOffline()) return;
        e.preventDefault();
        enqueue({ id, number, action: "complete", body: completionBody(new FormData(e.currentTarget)) });
        setQueued(true);
      }}
    >
      <FormAlert state={f.state} />
      <Hidden values={{ id, signature: absent ? "" : signature }} />
      {checklist.length > 0 && (
        <fieldset className="flex flex-col gap-2">
          <legend className="mb-1 font-medium">{t("field.checklist")}</legend>
          {checklist.map((p) =>
            p.kind === "bool" ? (
              <label key={p.key} className="flex items-center gap-2 text-sm">
                <input type="checkbox" name={`check_${p.key}`} />
                {p.label}
                {p.required && <span className="text-danger">*</span>}
              </label>
            ) : (
              <Field
                key={p.key}
                name={`check_${p.key}`}
                type={p.kind === "number" ? "number" : "text"}
                step="any"
                required={p.required}
                label={p.label}
              />
            ),
          )}
          {f.err("checklist") && <p className="text-sm text-danger">{f.err("checklist")}</p>}
        </fieldset>
      )}
      <TextArea name="report" required label={t("field.form.report")} error={f.err("report")} />
      <fieldset className="flex flex-col gap-2">
        <legend className="mb-1 font-medium">{t("field.parts")}</legend>
        {Array.from({ length: lines }, (_, n) => (
          <div key={n} className="grid grid-cols-[1fr_5rem_6rem] gap-2">
            {products.length > 0 && (
              <div className="col-span-3">
                <Select
                  picker
                  name="part_product"
                  label={t("field.form.partProduct")}
                  placeholder={t("field.form.noProduct")}
                  options={products}
                />
              </div>
            )}
            <Field name="part_label" label={t("field.form.partLabel")} />
            <Field
              name="part_quantity"
              type="number"
              step="any"
              min="0"
              label={t("field.form.quantity")}
              defaultValue="1"
            />
            <Field name="part_cost" type="number" step="any" min="0" label={t("field.form.unitCost")} />
          </div>
        ))}
        {f.err("parts") && <p className="text-sm text-danger">{f.err("parts")}</p>}
        <button type="button" className="btn-secondary self-start" onClick={() => setLines((n) => n + 1)}>
          {t("field.form.addPart")}
        </button>
      </fieldset>
      <fieldset className="flex flex-col gap-2">
        <legend className="mb-1 font-medium">
          {t("field.form.signature")}
          {requiresSignature && <span className="text-danger"> *</span>}
        </legend>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={absent} onChange={(e) => setAbsent(e.target.checked)} />
          {t("field.form.customerAbsent")}
        </label>
        {absent ? (
          <Field name="customer_absent_reason" required label={t("field.form.absentReason")} />
        ) : (
          <>
            <Field name="signed_by" label={t("field.form.signedBy")} error={f.err("signed_by")} />
            <SignaturePad onChange={setSignature} />
          </>
        )}
        {f.err("signature") && <p className="text-sm text-danger">{f.err("signature")}</p>}
      </fieldset>
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("field.complete")}
      </button>
    </ActionForm>
  );
}

/** F01 — create (with a customer) or edit a site. */
export function SiteForm({
  entityId,
  customers,
  site,
}: {
  entityId: number;
  customers?: Opt[];
  site?: {
    id: string;
    name: string;
    address: string;
    city: string;
    latitude: string | null;
    longitude: string | null;
    phone: string;
    access_notes: string;
  };
}) {
  const { t } = useT();
  const f = useForm(saveSite);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId, id: site?.id ?? "" }} />
      {customers && (
        <Select
          picker
          name="customer_id"
          required
          label={t("field.form.customer")}
          placeholder="—"
          options={customers}
          error={f.err("customer_id")}
        />
      )}
      <Field
        name="name"
        required={!customers}
        label={t("field.site.name")}
        defaultValue={site?.name}
        error={f.err("name")}
      />
      <Field name="address" label={t("field.site.address")} defaultValue={site?.address} />
      <Field name="city" label={t("field.site.city")} defaultValue={site?.city} />
      <div className="grid grid-cols-2 gap-2">
        <Field
          name="latitude"
          label={t("field.site.latitude")}
          defaultValue={site?.latitude ?? ""}
          error={f.err("latitude")}
        />
        <Field
          name="longitude"
          label={t("field.site.longitude")}
          defaultValue={site?.longitude ?? ""}
          error={f.err("longitude")}
        />
      </div>
      <Field name="phone" type="tel" label={t("field.site.phone")} defaultValue={site?.phone} />
      <TextArea name="access_notes" label={t("field.site.access")} defaultValue={site?.access_notes} />
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("field.save")}
      </button>
    </ActionForm>
  );
}

/** F03 — declare or update a technician. */
export function TechnicianForm({
  entityId,
  members,
  units,
  tech,
}: {
  entityId: number;
  members: Opt[];
  units: Opt[];
  tech?: { user_id: number; unit_id: number | null; skills: string[]; color: string; is_active: boolean };
}) {
  const { t } = useT();
  const f = useForm(saveTechnician);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId }} />
      {tech ? (
        <Hidden values={{ user_id: tech.user_id }} />
      ) : (
        <Select
          picker
          name="user_id"
          required
          label={t("field.tech.person")}
          placeholder="—"
          options={members}
          error={f.err("user_id")}
        />
      )}
      <Select
        name="unit_id"
        label={t("field.tech.unit")}
        placeholder="—"
        options={units}
        defaultValue={tech?.unit_id ?? ""}
      />
      <Field
        name="skills"
        label={t("field.tech.skills")}
        hint={t("field.tech.skillsHint")}
        defaultValue={tech?.skills.join(", ")}
      />
      <Field name="color" type="color" label={t("field.tech.color")} defaultValue={tech?.color ?? "#2563eb"} />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="is_active" defaultChecked={tech?.is_active ?? true} /> {t("field.tech.active")}
      </label>
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("field.save")}
      </button>
    </ActionForm>
  );
}

const pointLine = (p: Point) =>
  `${p.required ? "* " : ""}${p.label}${p.kind === "bool" && !p.label.endsWith("?") ? " ?" : ""}${
    p.kind === "number" ? " #" : ""
  }`;

/** F02 — intervention type: code, prefix of the numbers, duration, skill, signature, checklist. */
export function TypeForm({
  entityId,
  type,
}: {
  entityId: number;
  type?: {
    code: string;
    label: string;
    prefix: string;
    kind: string;
    duration_minutes: number | null;
    skill: string;
    requires_signature: boolean;
    checklist: Point[];
    is_active: boolean;
    hourly_rate?: string | null;
  };
}) {
  const { t } = useT();
  const f = useForm(saveType);
  const kinds = ["corrective", "preventive", "installation", "other"];
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId }} />
      {type ? (
        <Hidden values={{ code: type.code }} />
      ) : (
        <Field name="code" required label={t("field.typeForm.code")} error={f.err("code")} />
      )}
      <Field
        name="label"
        required
        label={t("field.typeForm.label")}
        defaultValue={type?.label}
        error={f.err("labels")}
      />
      <Field
        name="prefix"
        required
        maxLength={6}
        label={t("field.typeForm.prefix")}
        defaultValue={type?.prefix}
        error={f.err("prefix")}
      />
      <Select
        name="kind"
        label={t("field.typeForm.kind")}
        options={kinds.map((k) => ({ value: k, label: t(`field.typeForm.kinds.${k}`) }))}
        defaultValue={type?.kind ?? "corrective"}
      />
      <Field
        name="duration_minutes"
        type="number"
        min="5"
        max="1440"
        label={t("field.typeForm.duration")}
        defaultValue={type?.duration_minutes ?? ""}
        error={f.err("duration_minutes")}
      />
      <Field name="skill" label={t("field.typeForm.skill")} defaultValue={type?.skill} />
      <Field
        name="hourly_rate"
        type="number"
        min="0"
        step="any"
        label={t("field.typeForm.hourlyRate")}
        defaultValue={type?.hourly_rate ?? ""}
        error={f.err("hourly_rate")}
      />
      <TextArea
        name="checklist"
        rows={6}
        label={t("field.typeForm.checklist")}
        hint={t("field.typeForm.checklistHint")}
        defaultValue={type?.checklist.map(pointLine).join("\n")}
        error={f.err("checklist")}
      />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="requires_signature" defaultChecked={type?.requires_signature ?? true} />{" "}
        {t("field.form.signature")}
      </label>
      {type && (
        <label className="flex items-center gap-2 text-sm">
          <input type="hidden" name="is_active" value="off" />
          <input type="checkbox" name="is_active" value="on" defaultChecked={type.is_active} /> {t("field.tech.active")}
        </label>
      )}
      <button type="submit" className="btn-primary self-start" disabled={f.pending}>
        {t("field.typeForm.save")}
      </button>
    </ActionForm>
  );
}
