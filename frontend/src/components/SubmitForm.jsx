import { useState } from "react";
import { submitJob } from "../api.js";

const MAX_MB = 10;

export default function SubmitForm({ onStarted }) {
  const [doc, setDoc] = useState(null);
  const [img, setImg] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    if (!doc) return;
    if (doc.size > MAX_MB * 1024 * 1024) return setError(`File is larger than ${MAX_MB} MB.`);   // speed only; server decides
    setBusy(true);
    try {
      const { job_id } = await submitJob(doc, img);
      onStarted(job_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <form onSubmit={onSubmit}>
        <label>Contract (PDF, DOCX or TXT, max {MAX_MB} MB)
          <input type="file" accept=".pdf,.docx,.txt" required onChange={(e) => setDoc(e.target.files[0])} />
        </label>
        <label>Signature page image (optional, PNG/JPG)
          <input type="file" accept=".png,.jpg,.jpeg" onChange={(e) => setImg(e.target.files[0] || null)} />
        </label>
        <button type="submit" className="primary" disabled={busy}>{busy ? "Uploading…" : "Analyse"}</button>
        <p className="error" role="alert">{error}</p>
      </form>
    </section>
  );
}
