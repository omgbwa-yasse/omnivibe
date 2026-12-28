"use client";

import { Minus, Plus } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";

export type Point = { id: number; title: string; lat: number; lng: number; color: string; link: string; info: { label: string; value: unknown }[] };

const TILE = 256;
const W = 960;
const H = 560;

function project(lat: number, lng: number, z: number) {
  const s = Math.sin((lat * Math.PI) / 180);
  const n = TILE * 2 ** z;
  return { x: ((lng + 180) / 360) * n, y: (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n };
}

function fit(points: Point[]) {
  if (!points.length) return { z: 5, cx: project(4.05, 9.7, 5).x, cy: project(4.05, 9.7, 5).y };
  for (let z = 17; z >= 2; z--) {
    const ps = points.map((p) => project(p.lat, p.lng, z));
    const xs = ps.map((p) => p.x);
    const ys = ps.map((p) => p.y);
    if (Math.max(...xs) - Math.min(...xs) < W * 0.85 && Math.max(...ys) - Math.min(...ys) < H * 0.85)
      return { z, cx: (Math.max(...xs) + Math.min(...xs)) / 2, cy: (Math.max(...ys) + Math.min(...ys)) / 2 };
  }
  return { z: 2, cx: 512, cy: 512 };
}

/** Add-on studio_maps: OpenStreetMap tiles with the records as coloured dots (no map library). */
export function StudioMap({ points }: { points: Point[] }) {
  const start = useMemo(() => fit(points), [points]);
  const [view, setView] = useState(start);
  const [open, setOpen] = useState<Point | null>(null);
  const [drag, setDrag] = useState<{ x: number; y: number } | null>(null);

  const zoom = (d: number) =>
    setView((v) => {
      const z = Math.max(2, Math.min(18, v.z + d));
      const k = 2 ** (z - v.z);
      return { z, cx: v.cx * k, cy: v.cy * k };
    });

  const left = view.cx - W / 2;
  const top = view.cy - H / 2;
  const tiles = [];
  const max = 2 ** view.z;
  for (let tx = Math.floor(left / TILE); tx <= Math.floor((left + W) / TILE); tx++)
    for (let ty = Math.floor(top / TILE); ty <= Math.floor((top + H) / TILE); ty++) {
      if (ty < 0 || ty >= max) continue;
      const wx = ((tx % max) + max) % max;
      tiles.push(
        // eslint-disable-next-line @next/next/no-img-element
        <img
          key={`${tx}-${ty}`}
          src={`https://tile.openstreetmap.org/${view.z}/${wx}/${ty}.png`}
          alt=""
          width={TILE}
          height={TILE}
          draggable={false}
          className="absolute max-w-none select-none"
          style={{ left: tx * TILE - left, top: ty * TILE - top }}
        />,
      );
    }

  return (
    <div
      className="relative overflow-hidden rounded-lg border border-line bg-gray-100"
      style={{ width: "100%", maxWidth: W, height: H, touchAction: "none" }}
      onPointerDown={(e) => setDrag({ x: e.clientX, y: e.clientY })}
      onPointerMove={(e) => {
        if (!drag) return;
        setView((v) => ({ ...v, cx: v.cx - (e.clientX - drag.x), cy: v.cy - (e.clientY - drag.y) }));
        setDrag({ x: e.clientX, y: e.clientY });
      }}
      onPointerUp={() => setDrag(null)}
      onPointerLeave={() => setDrag(null)}
    >
      {tiles}
      {points.map((p) => {
        const at = project(p.lat, p.lng, view.z);
        return (
          <button
            key={p.id}
            type="button"
            title={p.title}
            aria-label={p.title}
            onPointerDown={(e) => e.stopPropagation()}
            onClick={() => setOpen(p)}
            className="absolute size-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white shadow"
            style={{ left: at.x - left, top: at.y - top, background: p.color }}
          />
        );
      })}
      {open && (
        <div
          className="absolute z-10 max-w-xs rounded-lg bg-surface p-3 text-sm shadow-lg"
          style={{ left: Math.min(W - 260, project(open.lat, open.lng, view.z).x - left + 12), top: Math.max(8, project(open.lat, open.lng, view.z).y - top - 20) }}
          onPointerDown={(e) => e.stopPropagation()}
        >
          <p className="font-semibold">{open.title}</p>
          {open.info.map((i) => (
            <p key={i.label} className="text-muted">
              {i.label} : {String(i.value ?? "—")}
            </p>
          ))}
          <div className="mt-2 flex gap-2">
            <Link href={open.link} className="text-brand hover:underline">
              Ouvrir la liste
            </Link>
            <button type="button" className="text-muted hover:underline" onClick={() => setOpen(null)}>
              Fermer
            </button>
          </div>
        </div>
      )}
      <div className="absolute end-2 top-2 flex flex-col gap-1">
        <button type="button" className="btn-secondary p-1" aria-label="Zoom avant" onPointerDown={(e) => e.stopPropagation()} onClick={() => zoom(1)}>
          <Plus className="size-4" aria-hidden />
        </button>
        <button type="button" className="btn-secondary p-1" aria-label="Zoom arrière" onPointerDown={(e) => e.stopPropagation()} onClick={() => zoom(-1)}>
          <Minus className="size-4" aria-hidden />
        </button>
      </div>
      <span className="absolute bottom-0 end-0 bg-white/80 px-1 text-[10px]">© contributeurs OpenStreetMap</span>
    </div>
  );
}
