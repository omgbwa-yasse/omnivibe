import { NextResponse, type NextRequest } from "next/server";

import { isAssociationAddon } from "@/lib/association-addons";
import { exportList } from "@/lib/export-list";

export async function GET(req: NextRequest, { params }: { params: Promise<{ module: string; resource: string }> }) {
  const { module, resource } = await params;
  if (isAssociationAddon(module)) return NextResponse.json({ message: "Not found" }, { status: 404 });
  return exportList(req, { module, resource });
}
