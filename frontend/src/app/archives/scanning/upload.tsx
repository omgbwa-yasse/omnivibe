"use client";

import { useState, useTransition } from "react";

import { sendScans, type ScanResult } from "./actions";

/** Files of the scanner sent to a batch; the result lists the documents filed. */
export function ScanUpload({ batches }: { batches: { id: number; name: string }[] }) {
  const [batch, setBatch] = useState(batches[0] ? String(batches[0].id) : "");
  const [result, setResult] = useState<ScanResult | { message: string } | null>(null);
  const [pending, start] = useTransition();

  return (
    <form
      className="flex flex-col gap-3"
      action={(form) =>
        start(async () => {
          setResult(await sendScans(batch, form));
        })
      }
    >
      <label className="flex flex-col gap-1 text-sm">
        Lot
        <select className="input max-w-sm" value={batch} onChange={(e) => setBatch(e.target.value)} required>
          {batches.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
            </option>
          ))}
        </select>
      </label>
      <label className="flex flex-col gap-1 text-sm">
        Fichiers du scanner (PDF, PNG, JPEG, TIFF)
        <input className="input max-w-sm" type="file" name="files" multiple accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff" required />
      </label>
      <div>
        <button type="submit" className="btn-primary" disabled={pending || !batch}>
          {pending ? "Traitement…" : "Envoyer et classer"}
        </button>
      </div>
      {result && "message" in result && <p className="text-sm text-danger">{result.message}</p>}
      {result && "filed" in result && (
        <div className="text-sm" role="status">
          <p>
            {result.filed.length} document(s) classé(s) · lot : {result.documents} document(s), {result.pages} page(s)
          </p>
          <ul className="list-disc ps-5">
            {result.filed.map((d) => (
              <li key={d.document}>
                <a className="text-brand hover:underline" href={`/archives/${d.document}`}>
                  {d.title}
                </a>{" "}
                ({d.pages} p.)
              </li>
            ))}
          </ul>
          {result.errors.map((e, i) => (
            <p key={`${e.file}-${i}`} className="text-danger">
              {e.document} : {e.error}
            </p>
          ))}
        </div>
      )}
    </form>
  );
}
