"use client";

import { toggleNavMode } from "@/lib/nav-mode";

import { useEffect } from "react";

/**
 * Keyboard shortcuts (design.md §6.1), as in  : Alt + letter.
 * - Alt+S  save: the primary submit button of the open dialog, else of the page
 * - Alt+N  new: the primary button of the control panel, else the first "+" button of the page
 * - Alt+V  validate: the record's primary action (ActionButtons)
 * - any element with `data-hotkey="x"` answers to Alt+X
 * Holding Alt shows the letter on each target.
 */
const VISIBLE = (el: Element) => (el as HTMLElement).offsetParent !== null && !(el as HTMLButtonElement).disabled;

function scope(): ParentNode {
  const dialogs = document.querySelectorAll("dialog[open]");
  return dialogs.length ? dialogs[dialogs.length - 1] : document;
}

function targets(): Map<string, HTMLElement> {
  const root = scope();
  const found = new Map<string, HTMLElement>();
  const pick = (key: string, selectors: string[]) => {
    if (found.has(key)) return;
    for (const sel of selectors) {
      const el = Array.from(root.querySelectorAll(sel)).find(VISIBLE);
      if (el) return void found.set(key, el as HTMLElement);
    }
  };
  for (const el of Array.from(root.querySelectorAll<HTMLElement>("[data-hotkey]")).filter(VISIBLE))
    if (!found.has(el.dataset.hotkey!)) found.set(el.dataset.hotkey!, el);
  pick("s", ['button[type="submit"].btn-primary']);
  if (root === document) pick("n", ["[data-control-panel] .btn-primary", "main .btn-primary:has(svg.lucide-plus)"]);
  return found;
}

export function Hotkeys() {
  useEffect(() => {
    let shown: HTMLElement[] = [];
    const hide = () => {
      shown.forEach((el) => el.removeAttribute("data-hotkey-hint"));
      shown = [];
    };
    const onDown = (e: KeyboardEvent) => {
      if (e.key === "Alt") {
        hide();
        for (const [key, el] of targets()) {
          el.setAttribute("data-hotkey-hint", key.toUpperCase());
          shown.push(el);
        }
        return;
      }
      if (!e.altKey || e.ctrlKey || e.metaKey || e.key.length !== 1) return;
      // Alt+M: side menu on / off (docs/menu-lateral.md).
      if (e.key.toLowerCase() === "m") {
        e.preventDefault();
        hide();
        toggleNavMode();
        return;
      }
      const el = targets().get(e.key.toLowerCase());
      if (!el) return;
      e.preventDefault();
      hide();
      el.focus();
      el.click();
    };
    const onUp = (e: KeyboardEvent) => e.key === "Alt" && hide();
    window.addEventListener("keydown", onDown);
    window.addEventListener("keyup", onUp);
    window.addEventListener("blur", hide);
    return () => {
      window.removeEventListener("keydown", onDown);
      window.removeEventListener("keyup", onUp);
      window.removeEventListener("blur", hide);
    };
  }, []);
  return null;
}
