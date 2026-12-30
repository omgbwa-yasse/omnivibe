import type { JSONContent } from "@tiptap/core";
import { Fragment, memo } from "react";

import { ChartView } from "../sheet/chart";
import { readTyped } from "../sheet/format";
import { H, ink, themeOf, W, type ChartSpec, type ElJson, type SlideJson, type Theme } from "./model";

/** Draws the text of a box without an editor (thumbnails, presentation, print). */
export function RichText({ node }: { node: JSONContent }): React.ReactNode {
  const inner = (node.content ?? []).map((n, i) => <RichText key={i} node={n} />);
  const align = node.attrs?.textAlign as React.CSSProperties["textAlign"];
  switch (node.type) {
    case "text": {
      let out: React.ReactNode = node.text;
      for (const m of node.marks ?? []) {
        const a = (m.attrs ?? {}) as Record<string, string | null>;
        if (m.type === "bold") out = <strong>{out}</strong>;
        else if (m.type === "italic") out = <em>{out}</em>;
        else if (m.type === "underline") out = <u>{out}</u>;
        else if (m.type === "strike") out = <s>{out}</s>;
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
      return <p style={{ textAlign: align }}>{inner.length ? inner : <br />}</p>;
    case "heading":
      return <h3 style={{ textAlign: align }}>{inner}</h3>;
    case "bulletList":
      return <ul>{inner}</ul>;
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
        <Cell colSpan={(node.attrs?.colspan as number) ?? 1} rowSpan={(node.attrs?.rowspan as number) ?? 1}>
          {inner}
        </Cell>
      );
    }
    default:
      return <Fragment>{inner}</Fragment>;
  }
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

export function ShapeView({ e, theme }: { e: ElJson; theme: Theme }) {
  const fill = ink(e.fill, theme) ?? "none";
  const stroke = ink(e.stroke, theme) ?? "none";
  const { w, h } = e;
  const line = { fill, stroke, strokeWidth: e.stroke ? 3 : 0 };
  const half = e.stroke ? 1.5 : 0;
  return (
    <svg width={w} height={h} className="absolute inset-0 overflow-visible" aria-hidden>
      {e.shape === "ellipse" ? (
        <ellipse cx={w / 2} cy={h / 2} rx={w / 2 - half} ry={h / 2 - half} {...line} />
      ) : e.shape === "triangle" ? (
        <polygon points={`${w / 2},${half} ${w - half},${h - half} ${half},${h - half}`} {...line} />
      ) : e.shape === "arrow" ? (
        <polygon
          points={`0,${h * 0.25} ${w - Math.min(w / 2, h / 2)},${h * 0.25} ${w - Math.min(w / 2, h / 2)},0 ${w},${h / 2} ${w - Math.min(w / 2, h / 2)},${h} ${w - Math.min(w / 2, h / 2)},${h * 0.75} 0,${h * 0.75}`}
          {...line}
        />
      ) : e.shape === "line" ? (
        <line
          x1={0}
          y1={h / 2}
          x2={w}
          y2={h / 2}
          stroke={stroke === "none" ? fill : stroke}
          strokeWidth={Math.max(2, Math.min(h, 12))}
        />
      ) : (
        <rect
          x={half}
          y={half}
          width={Math.max(0, w - 2 * half)}
          height={Math.max(0, h - 2 * half)}
          rx={e.shape === "round" ? Math.min(w, h) * 0.16 : 0}
          {...line}
        />
      )}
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
    labels: rows.map((r) => r[0] ?? ""),
    series: head.slice(1, 9).map((name, i) => ({ name, values: rows.map((r) => num(r[i + 1])) })),
  };
}

export function ElementView({ e, theme, locale }: { e: ElJson; theme: Theme; locale: string }) {
  return (
    <div
      className="absolute"
      style={{ left: e.x, top: e.y, width: e.w, height: e.h, transform: e.rot ? `rotate(${e.rot}deg)` : undefined }}
    >
      {e.type === "shape" && <ShapeView e={e} theme={theme} />}
      {e.type === "image" && e.src && (
        // eslint-disable-next-line @next/next/no-img-element -- private picture served by a relay
        <img src={e.src} alt={e.alt ?? ""} className="size-full object-contain" draggable={false} />
      )}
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
      {e.doc && (
        <div
          className={`office-text office-box ${e.type === "shape" ? "office-box-shape" : ""}`}
          style={boxStyle(e, theme)}
        >
          <RichText node={e.doc} />
        </div>
      )}
    </div>
  );
}

/** A whole slide at its natural size (1280 × 720). */
export const SlideView = memo(function SlideView({
  slide,
  theme,
  locale,
  hide,
}: {
  slide: SlideJson;
  theme: string;
  locale: string;
  hide?: string;
}) {
  const t = themeOf(theme);
  return (
    <div className="office-slide" style={{ width: W, height: H, background: ink(slide.bg ?? "back", t) }}>
      {slide.elements.map((e) => e.id !== hide && <ElementView key={e.id} e={e} theme={t} locale={locale} />)}
    </div>
  );
});

/** The same slide, fitted to a width. */
export function ScaledSlide({ width, ...rest }: { width: number; slide: SlideJson; theme: string; locale: string }) {
  return (
    <div className="overflow-hidden text-start" style={{ width, height: (width * H) / W }}>
      <div style={{ transform: `scale(${width / W})`, transformOrigin: "0 0" }}>
        <SlideView {...rest} />
      </div>
    </div>
  );
}
