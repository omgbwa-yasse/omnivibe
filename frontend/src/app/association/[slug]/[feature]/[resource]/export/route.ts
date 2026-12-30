import type { NextRequest } from "next/server";

import { addonModule } from "@/lib/association-addons";
import { associationScope } from "@/lib/association-scope";
import { exportList } from "@/lib/export-list";

type Params = Promise<{ slug: string; feature: string; resource: string }>;

export async function GET(req: NextRequest, { params }: { params: Params }) {
  const { slug, feature, resource } = await params;
  const scope = await associationScope(slug, feature, `/${resource}/export`);
  return exportList(req, { module: addonModule(feature), resource, scope });
}
