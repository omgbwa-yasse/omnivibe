"use client";

/** Opens the browser's print dialog (labels, receipts). */
export function PrintButton({ label = "Imprimer" }: { label?: string }) {
  return (
    <button type="button" className="btn-primary" onClick={() => window.print()}>
      {label}
    </button>
  );
}
