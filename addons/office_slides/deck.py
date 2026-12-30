"""Content of a presentation, as the editor saves it (frontend/src/components/office/slides/model.ts):
{"theme", "slides": [{"id", "bg", "notes", "elements": [{"id", "type", "z", "x", "y", "w", "h", …}]}]}, on a slide of
1280 × 720 pixels. The texts are the rich text shared with Notes and Word (modules/office/richtext.py)."""
from __future__ import annotations

import re
from typing import Any
from uuid import uuid4

from modules.office import richtext as rt

W, H = 1280, 720
MAX_SLIDES, MAX_ELEMENTS = 500, 200
TYPES = {"text", "shape", "image", "chart"}
# The same names as SHAPES in the editor (slides/shapes.ts, checked by a test) → name of the drawing in the file.
SHAPES = {"rect": "rect", "round": "roundRect", "ellipse": "ellipse", "triangle": "triangle", "rtriangle": "rtTriangle",
          "diamond": "diamond", "parallelogram": "parallelogram", "trapezoid": "trapezoid", "pentagon": "pentagon",
          "hexagon": "hexagon", "octagon": "octagon", "ring": "donut", "can": "can", "star": "star5", "heart": "heart",
          "cross": "plus", "bolt": "lightningBolt", "arrow": "rightArrow", "arrowleft": "leftArrow",
          "arrowup": "upArrow", "arrowdown": "downArrow", "arrowboth": "leftRightArrow", "chevron": "chevron",
          "tag": "homePlate", "bubble": "wedgeRoundRectCallout", "line": "line"}
CHARTS = {"bar", "stack", "hbar", "line", "area", "scatter", "pie", "donut"}
TRANSITIONS = {"fade", "push", "wipe", "zoom"}
CHOICES = {"dash": {"dash", "dot"}, "heads": {1, 2}, "fit": {"cover"}, "mask": {"round", "ellipse"},
           "anim": {"appear", "fade", "fly", "rise", "zoom", "spin"}, "animOn": {"with", "after"}}
LIMITS = {"alpha": (0, 100), "sw": (0, 100), "bright": (-100, 100), "contrast": (-100, 100), "rot": (-360, 360),
          "size": (1, 1000), "animAt": (0, 10_000)}
NAMED = ("text", "soft", "accent", "accent2", "back")
COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
# The same values as THEMES in the editor (checked by a test).
THEMES = {
    "clear": {"back": "#ffffff", "text": "#17202e", "soft": "#5b6678", "accent": "#1d4ed8", "accent2": "#c2410c",
              "title": "Calibri", "body": "Calibri"},
    "night": {"back": "#111f52", "text": "#ffffff", "soft": "#b9ccfb", "accent": "#f2a600", "accent2": "#5c85f0",
              "title": "Calibri", "body": "Calibri"},
    "forest": {"back": "#f6f8f3", "text": "#1c2b21", "soft": "#55655a", "accent": "#15803d", "accent2": "#a16207",
               "title": "Georgia", "body": "Calibri"},
    "earth": {"back": "#fdf8f1", "text": "#33241a", "soft": "#7a6656", "accent": "#c2410c", "accent2": "#0f766e",
              "title": "Georgia", "body": "Verdana"},
    "ink": {"back": "#17202e", "text": "#f6f8fb", "soft": "#b4bdcb", "accent": "#00b894", "accent2": "#ee7fac",
            "title": "Arial", "body": "Arial"},
}


def new_id() -> str:
    return uuid4().hex[:8]


def theme(content: dict) -> dict:
    return THEMES.get(content.get("theme"), THEMES["clear"])


def ink(color: str | None, colors: dict) -> str | None:
    """`#rrggbb` or the name of a theme colour → RRGGBB."""
    if not color:
        return None
    value = colors.get(color) if color in NAMED else color
    return value[1:].upper() if value and COLOR.match(value) else None


def element(kind: str, box: tuple, z: int, **more) -> dict:
    x, y, w, h = box
    out = {"id": new_id(), "type": kind, "z": z, "x": x, "y": y, "w": w, "h": h, **more}
    if kind in ("text", "shape"):
        out.setdefault("doc", rt.blank())
    return out


def doc(*lines: str) -> dict:
    return {"type": "doc", "content": [rt.node("paragraph", [rt.text_node(t)] if t else None) for t in lines]}


def slide(elements: list[dict], notes: str = "") -> dict:
    return {"id": new_id(), "notes": notes, "elements": elements}


def title_slide(title: dict | None = None, under: dict | None = None) -> dict:
    return slide([
        element("shape", (0, 0, 28, H), 0, shape="rect", fill="accent"),
        element("text", (120, 210, 1040, 170), 1, role="title", size=54, valign="bottom", doc=title or rt.blank()),
        element("text", (120, 400, 1040, 110), 2, role="body", size=24, valign="top", color="soft",
                doc=under or rt.blank())])


def content_slide(title: dict | None = None, body: dict | None = None) -> dict:
    long = body is not None and (len(rt.to_text(body)) > 500 or any(b["type"] == "table" for b in body["content"]))
    return slide([
        element("text", (80, 44, 1120, 96), 0, role="title", size=36, valign="middle", doc=title or rt.blank()),
        element("shape", (80, 146, 96, 6), 1, shape="rect", fill="accent"),
        element("text", (80, 180, 1120, 480), 2, role="body", size=16 if long else 22, valign="top",
                doc=body or rt.blank())])


def blank() -> dict:
    return {"theme": "clear", "slides": [title_slide()]}


def _number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 100_000


def validate(content: Any) -> None:
    slides = content.get("slides") if isinstance(content, dict) else None
    if not isinstance(slides, list) or not 0 < len(slides) <= MAX_SLIDES:
        raise ValueError("slides")
    for s in slides:
        if not isinstance(s, dict) or not isinstance(s.get("elements"), list) or len(s["elements"]) > MAX_ELEMENTS:
            raise ValueError("slide")
        if s.get("trans") and s["trans"] not in TRANSITIONS:
            raise ValueError("transition")
        if s.get("bg") and s["bg"] not in NAMED and not COLOR.match(str(s["bg"])):
            raise ValueError("background")
        for e in s["elements"]:
            if not isinstance(e, dict) or e.get("type") not in TYPES or not all(_number(e.get(k)) for k in "xywh"):
                raise ValueError("element")
            for k, allowed in CHOICES.items():
                if e.get(k) is not None and (not isinstance(e[k], (str, int)) or e[k] not in allowed):
                    raise ValueError(k)
            for k, (low, high) in LIMITS.items():
                if e.get(k) is not None and not (_number(e[k]) and low <= e[k] <= high):
                    raise ValueError(k)
            if e.get("crop") is not None:
                c = e["crop"]
                if not (isinstance(c, list) and len(c) == 4 and all(_number(v) and 0 <= v < 1 for v in c)
                        and c[0] + c[2] < 1 and c[1] + c[3] < 1):
                    raise ValueError("crop")
            if e["type"] == "shape" and e.get("shape") and e["shape"] not in SHAPES:
                raise ValueError("shape")
            if e["type"] == "chart":
                chart = e.get("chart")
                if not isinstance(chart, dict) or chart.get("type") not in CHARTS or \
                        not isinstance(chart.get("rows"), list):
                    raise ValueError("chart")
            for k in ("fill", "stroke", "color"):
                if e.get(k) and e[k] not in NAMED and not COLOR.match(str(e[k])):
                    raise ValueError("colour")
            if e.get("doc") is not None:
                rt.validate(e["doc"])
            # Pictures of this server only: an outside address would tell its owner who opens the presentation.
            if e["type"] == "image" and not str(e.get("src") or "").startswith("/office/"):
                raise ValueError("picture")


def texts(s: dict) -> list[str]:
    out = []
    for e in sorted(s["elements"], key=lambda e: e.get("z") or 0):
        if e.get("doc"):
            out.append(rt.to_text(e["doc"]))
        elif e.get("chart"):
            out.append("\n".join("\t".join(str(c) for c in r) for r in e["chart"].get("rows") or []))
    return [t for t in out if t]


def to_text(content: dict) -> str:
    out = []
    for i, s in enumerate(content["slides"], 1):
        parts = [f"— {i} —", *texts(s)]
        if (s.get("notes") or "").strip():
            parts.append(s["notes"].strip())
        out.append("\n".join(parts))
    return "\n\n".join(out)


def from_markdown(text: str) -> dict:
    """« # Title » opens the presentation, each « ## Title » a slide; what follows is its content."""
    groups: list[tuple[dict | None, list[dict]]] = []
    for b in rt.from_markdown(text)["content"]:
        if b["type"] == "horizontalRule":
            continue
        if b["type"] == "heading":
            groups.append((b, []))
        else:
            if not groups:
                groups.append((None, []))
            groups[-1][1].append(b)
    slides = []
    for head, body in groups:
        title = {"type": "doc", "content": [rt.node("paragraph", head.get("content"))]} if head else None
        under = {"type": "doc", "content": body} if body else None
        big = head and (head.get("attrs") or {}).get("level") == 1 and all(b["type"] == "paragraph" for b in body)
        slides.append((title_slide if big else content_slide)(title, under))
    return {"theme": "clear", "slides": slides or [title_slide()]}


def to_markdown(content: dict) -> str:
    out = []
    for s in content["slides"]:
        for e in sorted(s["elements"], key=lambda e: e.get("z") or 0):
            if not e.get("doc") or not rt.to_text(e["doc"]):
                continue
            out.append(f"## {' '.join(rt.to_text(e['doc']).split())}" if e.get("role") == "title"
                       else rt.to_markdown(e["doc"]).strip())
        if s.get("notes"):
            out.append("> " + s["notes"].replace("\n", "\n> "))
    return "\n\n".join(out) + "\n"
