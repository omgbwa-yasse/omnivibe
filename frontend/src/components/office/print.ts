/** Prints only the document (or saves it as PDF from the browser's print window). */
export function printHtml(
  html: HTMLElement,
  page: { size: string; margin: string; extra?: string },
  className = "office-text",
) {
  document.querySelector(".office-print-root")?.remove();
  const root = document.createElement("div");
  root.className = `office-print-root ${className}`;
  root.append(html);
  root.querySelectorAll("[contenteditable]").forEach((el) => el.removeAttribute("contenteditable"));
  root.querySelectorAll(".office-caret, .column-resize-handle, [data-resize-handle]").forEach((el) => el.remove());
  const style = document.createElement("style");
  style.textContent = `@page { size: ${page.size}; margin: ${page.margin}; ${page.extra ?? ""} }`;
  root.append(style);
  document.body.append(root);
  document.body.classList.add("office-printing");
  const done = () => {
    document.body.classList.remove("office-printing");
    root.remove();
  };
  window.addEventListener("afterprint", done, { once: true });
  const images = [...root.querySelectorAll("img")].map((i) => (i.complete ? null : i.decode().catch(() => undefined)));
  void Promise.all(images).then(() => window.print());
}
