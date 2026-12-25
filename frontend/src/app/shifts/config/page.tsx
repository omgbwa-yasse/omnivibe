import type { Metadata } from "next";
import { X } from "lucide-react";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { allRows, Unit, type UnitRow } from "@/lib/api";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { cycles, hm, posts, requirements, shiftTypes, teams } from "@/lib/shifts";

import { createReference, installDefaults, teamMember, toggleReference } from "../actions";
import { ShiftsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("shifts.tabs.config") };
}

const WEEKDAYS = [0, 1, 2, 3, 4, 5, 6];

/** F01–F04, F17 — shift types, posts, teams and members, rotation cycles, staffing needs; defaults (T11). */
export default async function ConfigPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let loaded;
  try {
    loaded = await Promise.all([
      shiftTypes(entity.id),
      posts(entity.id),
      teams(entity.id),
      cycles(entity.id),
      requirements(entity.id),
      allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")).catch(() => []),
      listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] })),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const [types, postList, teamList, cycleList, needs, units, emps] = loaded;
  const unitOpts = units.map((u) => ({ value: String(u.id), label: u.name }));
  const dayName = (d: number) => new Intl.DateTimeFormat(intl, { weekday: "long" }).format(new Date(2024, 0, 1 + d));
  const ent = <input type="hidden" name="entity_id" value={entity.id} />;
  const toggle = (kind: string, row: { id: string; is_active: boolean; is_system?: boolean }) => (
    <SubmitForm
      action={toggleReference}
      label={row.is_active ? t("shifts.archive") : t("shifts.restore")}
      tone="secondary"
    >
      <input type="hidden" name="kind" value={kind} />
      <input type="hidden" name="id" value={row.id} />
      <input type="hidden" name="active" value={row.is_active ? "false" : "true"} />
    </SubmitForm>
  );
  const status = (row: { is_active: boolean; is_system?: boolean }) => (
    <>
      {row.is_system && <Badge tone="brand">{t("shifts.system")}</Badge>}
      {!row.is_active && <Badge>{t("shifts.archived")}</Badge>}
    </>
  );

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("shifts.title"), href: "/shifts" }, { label: t("shifts.tabs.config") }]}
        actions={
          <SubmitForm action={installDefaults} label={t("shifts.installDefaults")} tone="secondary">
            {ent}
          </SubmitForm>
        }
      />
      <ShiftsTabs current="/shifts/config" />
      <div className="grid gap-4 p-4 lg:grid-cols-2">
        <section aria-labelledby="types" className="card p-4">
          <h2 id="types" className="mb-2 text-lg font-semibold">
            {t("shifts.shiftTypes")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {types.map((x) => (
              <li key={x.id} className="flex flex-wrap items-center gap-3 py-2">
                <span className="inline-block size-3 rounded-full" style={{ backgroundColor: x.color }} aria-hidden />
                <span className="w-12 font-medium">{x.code}</span>
                <span>{x.name}</span>
                <span className="text-muted tabular-nums">
                  {x.starts_at.slice(0, 5)}–{x.ends_at.slice(0, 5)} ({hm(x.minutes)})
                </span>
                {x.kind === "on_call" && <Badge tone="warning">{t("shifts.kind.on_call")}</Badge>}
                {status(x)}
                <span className="ml-auto">{toggle("shift-types", x)}</span>
              </li>
            ))}
          </ul>
          <SubmitForm action={createReference} label={t("shifts.add")} tone="secondary">
            {ent}
            <input type="hidden" name="kind" value="shift-types" />
            <Field name="code" label={t("shifts.code")} required className="w-20" />
            <Field name="name" label={t("shifts.name")} required className="w-40" />
            <Field name="starts_at" type="time" label={t("shifts.start")} required />
            <Field name="ends_at" type="time" label={t("shifts.end")} required />
            <Field
              name="break_minutes"
              type="number"
              min={0}
              max={600}
              label={t("shifts.breakMinutes")}
              className="w-24"
            />
            <Field name="color" type="color" label={t("shifts.color")} defaultValue="#2563eb" />
            <Select
              name="kind"
              label={t("shifts.kindLabel")}
              options={(["work", "on_call"] as const).map((k) => ({ value: k, label: t(`shifts.kind.${k}`) }))}
            />
          </SubmitForm>
        </section>

        <section aria-labelledby="posts" className="card p-4">
          <h2 id="posts" className="mb-2 text-lg font-semibold">
            {t("shifts.posts")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {postList.map((x) => (
              <li key={x.id} className="flex flex-wrap items-center gap-3 py-2">
                <span className="font-medium">{x.code}</span>
                <span>{x.name}</span>
                <span className="text-muted">{x.unit_name}</span>
                {x.qualification && <span className="text-muted">· {x.qualification}</span>}
                {status(x)}
                <span className="ml-auto">{toggle("posts", x)}</span>
              </li>
            ))}
          </ul>
          <SubmitForm action={createReference} label={t("shifts.add")} tone="secondary">
            {ent}
            <input type="hidden" name="kind" value="posts" />
            <Field name="code" label={t("shifts.code")} required className="w-24" />
            <Field name="name" label={t("shifts.name")} required className="w-40" />
            <Select name="unit_id" label={t("shifts.unit")} required options={unitOpts} />
            <Field name="qualification" label={t("shifts.qualification")} className="w-40" />
          </SubmitForm>
        </section>

        <section aria-labelledby="teams" className="card p-4 lg:col-span-2">
          <h2 id="teams" className="mb-2 text-lg font-semibold">
            {t("shifts.teams")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {teamList.map((x) => (
              <li key={x.id} className="space-y-2 py-3">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="font-medium">{x.code}</span>
                  <span>{x.name}</span>
                  <span className="text-muted">{x.unit_name}</span>
                  {status(x)}
                  <span className="ml-auto">{toggle("teams", x)}</span>
                </div>
                <ul className="flex flex-wrap gap-2">
                  {x.members.map((mb) => (
                    <li key={mb.employee_id} className="flex items-center gap-1 rounded border border-line px-2 py-0.5">
                      {mb.name} <span className="text-muted">+{mb.cycle_offset}</span>
                      <SubmitForm
                        action={teamMember}
                        label={
                          <X className="size-3.5" role="img" aria-label={t("shifts.removeMember", { name: mb.name })} />
                        }
                        confirm={t("shifts.removeMember", { name: mb.name }) + " ?"}
                        tone="secondary"
                        className="inline-flex"
                      >
                        <input type="hidden" name="id" value={x.id} />
                        <input type="hidden" name="remove" value={mb.employee_id} />
                      </SubmitForm>
                    </li>
                  ))}
                </ul>
                <SubmitForm action={teamMember} label={t("shifts.addMember")} tone="secondary">
                  <input type="hidden" name="id" value={x.id} />
                  <Select
                    picker
                    name="employee_id"
                    label={t("shifts.employee")}
                    required
                    options={emps.data
                      .filter((e) => !x.members.some((mb) => mb.employee_id === e.id))
                      .map((e) => ({ value: e.id, label: `${e.full_name} (${e.number})` }))}
                  />
                  <Field
                    name="cycle_offset"
                    type="number"
                    min={0}
                    max={55}
                    label={t("shifts.cycleOffset")}
                    className="w-24"
                    defaultValue="0"
                  />
                </SubmitForm>
              </li>
            ))}
          </ul>
          <SubmitForm action={createReference} label={t("shifts.add")} tone="secondary">
            {ent}
            <input type="hidden" name="kind" value="teams" />
            <Field name="code" label={t("shifts.code")} required className="w-24" />
            <Field name="name" label={t("shifts.name")} required className="w-40" />
            <Select name="unit_id" label={t("shifts.unit")} required options={unitOpts} />
          </SubmitForm>
        </section>

        <section aria-labelledby="cycles" className="card p-4">
          <h2 id="cycles" className="mb-2 text-lg font-semibold">
            {t("shifts.cycles")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {cycleList.map((x) => (
              <li key={x.id} className="flex flex-wrap items-center gap-3 py-2">
                <span className="font-medium">{x.code}</span>
                <span>{x.name}</span>
                <span className="font-mono text-xs text-muted">
                  {x.days.map((d) => d.shift_type_code || "R").join(" ")}
                </span>
                {status(x)}
                <span className="ml-auto">{toggle("cycles", x)}</span>
              </li>
            ))}
          </ul>
          <SubmitForm action={createReference} label={t("shifts.add")} tone="secondary">
            {ent}
            <input type="hidden" name="kind" value="cycles" />
            <Field name="code" label={t("shifts.code")} required className="w-24" />
            <Field name="name" label={t("shifts.name")} required className="w-40" />
            <Field name="starts_on" type="date" label={t("shifts.cycleStart")} required />
            <Field
              name="pattern"
              label={t("shifts.pattern")}
              required
              className="w-64"
              placeholder="M M AM AM N N R R"
            />
          </SubmitForm>
          <p className="mt-1 text-xs text-muted">{t("shifts.patternHint")}</p>
        </section>

        <section aria-labelledby="needs" className="card p-4">
          <h2 id="needs" className="mb-2 text-lg font-semibold">
            {t("shifts.requirements")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {needs.map((x) => (
              <li key={x.id} className="flex flex-wrap items-center gap-3 py-2">
                <span className="w-24">{dayName(x.weekday)}</span>
                <span>{x.post_name}</span>
                <span className="font-medium">{x.shift_type_code}</span>
                <span className="tabular-nums">× {x.headcount}</span>
                <span className="ml-auto">
                  <SubmitForm action={toggleReference} label={t("shifts.delete")} tone="secondary">
                    <input type="hidden" name="kind" value="requirements" />
                    <input type="hidden" name="id" value={x.id} />
                  </SubmitForm>
                </span>
              </li>
            ))}
          </ul>
          <SubmitForm action={createReference} label={t("shifts.add")} tone="secondary">
            {ent}
            <input type="hidden" name="kind" value="requirements" />
            <Select
              name="post_id"
              label={t("shifts.post")}
              required
              options={postList.filter((p) => p.is_active).map((p) => ({ value: p.id, label: p.name }))}
            />
            <Select
              name="shift_type_id"
              label={t("shifts.shiftType")}
              required
              options={types.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.code }))}
            />
            <Select
              name="weekday"
              label={t("shifts.weekday")}
              required
              options={WEEKDAYS.map((d) => ({ value: String(d), label: dayName(d) }))}
            />
            <Field
              name="headcount"
              type="number"
              min={1}
              max={500}
              label={t("shifts.headcount")}
              required
              className="w-20"
              defaultValue="1"
            />
          </SubmitForm>
        </section>
      </div>
    </>
  );
}
