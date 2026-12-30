import "server-only";

import { NextResponse, type NextRequest } from "next/server";

import { list, listColumns, resourceOf, schema, type FieldMeta, type Row } from "@/lib/apps";
import { currentEntity } from "@/lib/entity";
import { associationContext } from "@/lib/association-context";

const MAX_ROWS = 5000;

function cell(f: FieldMeta | null, row: Row): string {
  if (!f) return String(row._label ?? row.id);
  const raw = f.type === "relation" ? (row[`${f.field}_label`] ?? row[f.name]) : row[f.name];
  const choice = f.choices?.find((c) => c.value === String(raw));
  const v = choice ? choice.label : raw === null || raw === undefined ? "" : String(raw);
  return /[";\n\r]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v;
}

/** CSV export of a list (the selected ids, or every record matching the filters), ";" separated for Excel. */
export async function exportList(
  req: NextRequest,
  { module, resource, scope }: { module: string; resource: string; scope?: { associationId: number; entityId: number } },
) {
  const entity = scope ? { id: scope.entityId } : await currentEntity().catch(() => null);
  if (!entity) return NextResponse.json({ message: "No entity" }, { status: 400 });
  const s = await schema(module);
  const r = resourceOf(s, resource);
  if (!r) return NextResponse.json({ message: "Not found" }, { status: 404 });
  const q = req.nextUrl.searchParams;
  const ids = (q.get("ids") ?? "").split(",").filter((v) => /^\d+$/.test(v));
  const stateKey = r.fields.find((f) => f.field === "state" || f.field === "status")?.field ?? "state";
  const associationScope = r.association_filter && !scope ? await associationContext(entity.id) : null;
  const rows: Row[] = [];
  for (let offset = 0; offset < MAX_ROWS; offset += 200) {
    const page = await list(r.endpoint, {
      entity: entity.id,
      ...((scope?.associationId ?? associationScope?.selectedId) && r.association_filter
        ? { [r.association_filter]: scope?.associationId ?? associationScope!.selectedId! }
        : {}),
      limit: 200,
      offset,
      ordering: q.get("ordering") || "-id",
      q: q.get("q") ?? undefined,
      [stateKey]: r.has_state ? (q.get("state") ?? undefined) : undefined,
      id__in: ids.length ? ids.join(",") : undefined,
    });
    rows.push(...page.data);
    if (page.data.length < 200) break;
  }
  const cols = [null, ...listColumns(r), ...r.fields.filter((f) => !listColumns(r).includes(f) && f.name !== "id")];
  const head = ["Fiche", ...cols.slice(1).map((f) => f!.label)].join(";");
  const body = rows.map((row) => cols.map((f) => cell(f, row)).join(";")).join("\r\n");
  return new NextResponse(`\uFEFF${head}\r\n${body}\r\n`, {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": `attachment; filename="${module}-${resource}.csv"`,
    },
  });
}
