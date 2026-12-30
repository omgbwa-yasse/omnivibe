import type { JSONContent } from "@tiptap/core";
import { Fragment, memo } from "react";

import { ChartView } from "../sheet/chart";
import { readTyped } from "../sheet/format";
import { safeColor, signOf } from "../rich/nodes";
import { mathElement } from "../rich/tex";
import { steps } from "./arrange";
import { H, ink, themeOf, W, type ChartSpec, type ElJson, type SlideJson, type Theme } from "./model";
import { shapePath } from "./shapes";

/** Draws the text of a box without an editor (thumbnails, presentation, print). */
export function RichText({ node }: { node: JSONContent }): React.ReactNode {
  const inner = (node.content ?? []).map((n, i) => <RichText key={i} node={n} />);
  const a0 = (node.attrs ?? {}) as Record<string, unknown>;
  const align: React.CSSProperties = {
    textAlign: a0.textAlign as React.CSSProperties["textAlign"],
    marginInlineStart: a0.indent ? `${Number(a0.indent) * 2.5}em` : undefined,
    paddingTop: a0.before ? `${Number(a0.before)}pt` : undefined,
    paddingBottom: a0.after ? `${Number(a0.after)}pt` : undefined,
  };
  switch (node.type) {
    case "text": {
      let out: React.ReactNode = node.text;
      for (const m of node.marks ?? []) {
        const a = (m.attrs ?? {}) as Record<string, string | null>;
        if (m.type === "bold") out = <strong>{out}</strong>;
        else if (m.type === "italic") out = <em>{out}</em>;
        else if (m.type === "underline") out = <u>{out}</u>;
        else if (m.type === "strike") out = <s>{out}</s>;
        else if (m.type === "subscript") out = <sub>{out}</sub>;
        else if (m.type === "superscript") out = <sup>{out}</sup>;
        else if (m.type === "code") out = <code>{out}</code>;
        else if (m.type === "highlight")
          out = <mark style={{ background: a.color ?? "#fff2a8", color: "inherit" }}>{out}</mark>;
        else if (m.type === "link")
          out = (
            <a href={/^(https?:|mailto:)/i.test(a.href ?? "") ? a.href! : undefined} target="_blank" rel="noreferrer">
              {out}
            </a>
          );
        else if (m.type === "textStyle")
          out = (
            <span
              style={{
                color: a.color ?? undefined,
                fontSize: a.fontSize ?? undefined,
                fontFamily: a.fontFamily ?? undefined,
                lineHeight: a.lineHeight ?? undefined,
              }}
            >
              {out}
            </span>
          );
      }
      return out;
    }
    case "hardBreak":
      return <br />;
    case "paragraph":
      return <p style={align}>{inner.length ? inner : <br />}</p>;
    case "heading":
      return <h3 style={align}>{inner}</h3>;
    case "chip":
      return <span className="office-chip">{String(a0.label ?? "")}</span>;
    case "equation":
      return <Equation tex={String(a0.tex ?? "")} />;
    case "footnote":
      return <sup title={String(a0.note ?? "")}>*</sup>;
    case "bulletList":
      return <ul style={a0.sign ? { listStyleType: signOf(a0.sign) } : undefined}>{inner}</ul>;
    case "orderedList":
      return <ol start={(node.attrs?.start as number) ?? 1}>{inner}</ol>;
    case "taskList":
      return <ul data-type="taskList">{inner}</ul>;
    case "taskItem":
      return (
        <li data-checked={!!node.attrs?.checked}>
          <label>{node.attrs?.checked ? "☑" : "☐"}</label>
          <div>{inner}</div>
        </li>
      );
    case "listItem":
      return <li>{inner}</li>;
    case "blockquote":
      return <blockquote>{inner}</blockquote>;
    case "codeBlock":
      return <pre>{inner}</pre>;
    case "horizontalRule":
      return <hr />;
    case "table":
      return (
        <table>
          <tbody>{inner}</tbody>
        </table>
      );
    case "tableRow":
      return <tr>{inner}</tr>;
    case "tableHeader":
    case "tableCell": {
      const Cell = node.type === "tableHeader" ? "th" : "td";
      return (
        <Cell
          colSpan={(node.attrs?.colspan as number) ?? 1}
          rowSpan={(node.attrs?.rowspan as number) ?? 1}
          style={{ background: safeColor(a0.bg) || undefined }}
        >
          {inner}
        </Cell>
      );
    }
    default:
      return <Fragment>{inner}</Fragment>;
  }
}

function Equation({ tex }: { tex: string }) {
  return <span ref={(el) => el?.replaceChildren(mathElement(tex))} />;
}

/** Style shared by the drawing and the editor of a text box. */
export function boxStyle(e: ElJson, theme: Theme): React.CSSProperties {
  return {
    color: ink(e.color ?? "text", theme),
    fontSize: `${e.size ?? 18}pt`,
    fontFamily: `${e.role === "title" ? theme.title : theme.body}, Arial, sans-serif`,
    fontWeight: e.role === "title" ? 700 : undefined,
    justifyContent: e.valign === "middle" ? "center" : e.valign === "bottom" ? "flex-end" : "flex-start",
  };
}

const DASH = { dash: [4, 3], dot: [1, 1.5] };
export function ShapeView({ e, theme }: { e: ElJson; theme: Theme }) {
  const fill = ink(e.fill, theme) ?? "none";
  const stroke = ink(e.stroke, theme) ?? "none";
  const { w, h } = e;
  if (e.shape === "line") {
    const width = e.sw ?? Math.max(2, Math.min(h, 12));
    const color = stroke === "none" ? fill : stroke;
    const [y, tip] = [h / 2, width * 3];
    const head = (x: number, to: number) =>
      `${x},${y} ${x - to * tip},${y - width * 1.5} ${x - to * tip},${y + width * 1.5}`;
    return (
      <svg width={w} height={h} className="absolute inset-0 overflow-visible" aria-hidden>
        <line
          x1={e.heads === 2 ? tip * 0.8 : 0}
          y1={y}
          x2={e.heads ? w - tip * 0.8 : w}
          y2={y}
          stroke={color}
          strokeWidth={width}
          strokeDasharray={e.dash && DASH[e.dash].map((n) => n * width).join(" ")}
        />
        {e.heads && <polygon points={head(w, 1)} fill={color} />}
        {e.heads === 2 && <polygon points={head(0, -1)} fill={color} />}
      </svg>
    );
  }
  const width = e.stroke ? (e.sw ?? 3) : 0;
  return (
    <svg width={w} height={h} className="absolute inset-0 overflow-visible" aria-hidden>
      <path
        d={shapePath(e.type === "shape" ? (e.shape ?? "rect") : "rect", Math.max(1, w - width), Math.max(1, h - width))}
        transform={`translate(${width / 2} ${width / 2})`}
        fill={fill}
        fillRule="evenodd"
        stroke={stroke}
        strokeWidth={width}
        strokeLinejoin="round"
        strokeDasharray={e.dash && DASH[e.dash].map((n) => n * width).join(" ")}
      />
    </svg>
  );
}

export function chartOfRows(spec: ChartSpec) {
  const [head = [], ...rows] = spec.rows;
  const num = (t: string | undefined) => {
    const { v } = readTyped(t ?? "", "fr");
    return typeof v === "number" ? v : null;
  };
  return {
    xs: rows.map((r) => num(r[0])),
    labels: rows.map((r) => r[0] ?? ""),
    series: head.slice(1, 9).map((name, i) => ({ name, values: rows.map((r) => num(r[i + 1])) })),
  };
}

const RADIUS = { round: "16%", ellipse: "50%" };
function PictureView({ e, theme }: { e: ElJson; theme: Theme }) {
  const [l, t, r, b] = e.crop ?? [0, 0, 0, 0];
  const [kw, kh] = [Math.max(0.05, 1 - l - r), Math.max(0.05, 1 - t - b)];
  const filter = [
    e.bright && `brightness(${1 + e.bright / 100})`,
    e.contrast && `contrast(${1 + e.contrast / 100})`,
    e.gray && "grayscale(1)",
  ].filter(Boolean);
  const stroke = ink(e.stroke, theme);
  return (
    <div
      className="absolute inset-0 overflow-hidden"
      style={{
        borderRadius: e.mask && RADIUS[e.mask],
        border:
          stroke && `${e.sw ?? 3}px ${e.dash ? `${e.dash}${e.dash === "dot" ? "ted" : "ed"}` : "solid"} ${stroke}`,
      }}
    >
      {/* eslint-disable-next-line @next/next/no-img-element -- private picture served by a relay */}
      <img
        src={e.src}
        alt={e.alt ?? ""}
        draggable={false}
        className="absolute max-w-none"
        style={{
          left: `${(-l / kw) * 100}%`,
          top: `${(-t / kh) * 100}%`,
          width: `${100 / kw}%`,
          height: `${100 / kh}%`,
          objectFit: e.crop ? "fill" : (e.fit ?? "contain"),
          filter: filter.length ? filter.join(" ") : undefined,
        }}
      />
    </div>
  );
}

export type Play = { step: number; delay: number; now: number };
export function ElementView({
  e,
  theme,
  locale,
  play,
}: {
  e: ElJson;
  theme: Theme;
  locale: string;
  /** In the show: the click that brings the element, and the current one. */
  play?: Play;
}) {
  const flip = [e.flipX && "scaleX(-1)", e.flipY && "scaleY(-1)"].filter(Boolean).join(" ");
  const moves = play && play.step === play.now && e.anim !== "appear";
  return (
    <div
      className={`absolute ${moves ? "office-shared-anim" : ""}`}
      style={{
        left: e.x,
        top: e.y,
        width: e.w,
        height: e.h,
        visibility: play && play.step > play.now ? "hidden" : undefined,
        ...(moves ? { animationName: `office-a-${e.anim}`, animationDelay: `${play.delay}s` } : {}),
      }}
    >
      <div className="absolute inset-0" style={{ transform: e.rot ? `rotate(${e.rot}deg)` : undefined }}>
        <div
          className="absolute inset-0"
          style={{
            transform: flip || undefined,
            opacity: e.alpha === undefined ? undefined : e.alpha / 100,
            filter: e.shadow ? "drop-shadow(0 5px 8px rgb(0 0 0 / 0.35))" : undefined,
          }}
        >
          {(e.type === "shape" || (e.type === "text" && (e.fill || e.stroke))) && <ShapeView e={e} theme={theme} />}
          {e.type === "image" && e.src && <PictureView e={e} theme={theme} />}
          {e.type === "chart" && e.chart && (
            <div className="size-full overflow-hidden rounded bg-white">
              <ChartView
                type={e.chart.type}
                data={chartOfRows(e.chart)}
                width={e.w}
                height={e.h}
                locale={locale}
                other={locale === "en" ? "Others" : "Autres"}
              />
            </div>
          )}
        </div>
        {e.doc && (
          <div
            className={`office-text office-box ${e.type === "shape" ? "office-box-shape" : ""}`}
            style={boxStyle(e, theme)}
          >
            <RichText node={e.doc} />
          </div>
        )}
      </div>
    </div>
  );
}

/** A whole slide at its natural size (1280 × 720). */
export const SlideView = memo(function SlideView({
  slide,
  theme,
  locale,
  number,
  now,
}: {
  slide: SlideJson;
  theme: string;
  locale: string;
  /** Printed at the bottom when the presentation numbers its slides. */
  number?: number;
  /** In the show, the click reached: animated elements wait for theirs. */
  now?: number;
}) {
  const t = themeOf(theme);
  const plan = now === undefined ? undefined : steps(slide).of;
  return (
    <div className="office-slide" style={{ width: W, height: H, background: ink(slide.bg ?? "back", t) }}>
      {slide.elements.map((e) => (
        <ElementView
          key={e.id}
          e={e}
          theme={t}
          locale={locale}
          play={plan?.[e.id] && now !== undefined ? { ...plan[e.id], now } : undefined}
        />
      ))}
      <SlideNumber n={number} theme={t} />
    </div>
  );
});
export function SlideNumber({ n, theme }: { n?: number; theme: Theme }) {
  if (n === undefined) return null;
  return (
    <span className="absolute text-end" style={{ right: 32, bottom: 20, fontSize: "14pt", color: theme.soft }}>
      {n}
    </span>
  );
}

/** The same slide, fitted to a width. */
export function ScaledSlide({
  width,
  ...rest
}: {
  width: number;
  slide: SlideJson;
  theme: string;
  locale: string;
  number?: number;
  now?: number;
}) {
  return (
    <div className="overflow-hidden text-start" style={{ width, height: (width * H) / W }}>
      <div style={{ transform: `scale(${width / W})`, transformOrigin: "0 0" }}>
        <SlideView {...rest} />
      </div>
    </div>
  );
}
