import Link from "next/link";

import { modulesFor } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

/** A link to an add-on screen, shown only when the add-on is enabled for the current entity. */
export async function AddonLink({ addon, href, label }: { addon: string; href: string; label: string }) {
  const entity = await currentEntity().catch(() => null);
  if (!entity) return null;
  const on = (await modulesFor(entity.id).catch(() => [])).some((m) => m.name === addon && m.enabled !== false);
  return on ? (
    <Link href={href} className="btn-secondary">
      {label}
    </Link>
  ) : null;
}
