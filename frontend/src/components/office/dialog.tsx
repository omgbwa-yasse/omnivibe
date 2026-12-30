"use client";

import { X } from "lucide-react";
import { useEffect, useRef } from "react";

export function Dialog({
  title,
  closeLabel,
  onClose,
  children,
}: {
  title: string;
  closeLabel: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (!ref.current?.open) ref.current?.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onClose={onClose}
      onClick={(e) => e.target === ref.current && ref.current?.close()}
      className="m-auto w-[min(36rem,calc(100vw-1.5rem))] rounded-lg border border-line bg-surface p-0 text-fg shadow-lg backdrop:bg-black/40"
    >
      <div className="flex items-center gap-2 border-b border-line px-4 py-3">
        <h2 className="me-auto min-w-0 truncate font-semibold">{title}</h2>
        <button
          type="button"
          aria-label={closeLabel}
          onClick={() => ref.current?.close()}
          className="inline-flex size-8 items-center justify-center rounded-md hover:bg-gray-100 dark:hover:bg-gray-800 pointer-coarse:size-11"
        >
          <X className="size-4" aria-hidden />
        </button>
      </div>
      <div className="max-h-[70dvh] overflow-y-auto p-4">{children}</div>
    </dialog>
  );
}
