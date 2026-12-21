import { useState } from "react";
import { submitJob } from "../api.js";

const MAX_MB = 10;

function Drop({ icon, title, hint, accept, file, onFile, required }) {
  const [over, setOver] = useState(false);
  return (
    <label className={`drop${over ? " over" : ""}${file ? " filled" : ""}`}
      onDragEnter={() => setOver(true)} onDragLeave={() => setOver(false)} onDrop={() => setOver(false)}>
      <span className="icon" aria-hidden="true">{icon}</span>
      <b>{title}</b>
      <small>{hint}</small>
      {file && <span className="file">{file.name}</span>}
      <input type="file" accept={accept} required={required} onChange={(e) => onFile(e.target.files[0] || null)} />
    </label>
  );
}

export default function SubmitForm({ onStarted }) {
  const [doc, setDoc] = useState(null);
  const [img, setImg] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    if (!doc) return;
    if (doc.size > MAX_MB * 1024 * 1024) return setError(`That file is larger than ${MAX_MB} MB. Choose a smaller one.`);   // speed only; server decides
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
      <h2>Check a contract</h2>
      <p className="lead">Upload a contract. We read it, compare it with your playbook, and tell you whether to approve it, review it, or escalate it. Every point shows where it came from.</p>
      <form onSubmit={onSubmit}>
        <div className="drops">
          <Drop icon="📄" title="Contract" hint={`PDF, Word or text, up to ${MAX_MB} MB. Click or drop a file.`} accept=".pdf,.docx,.txt" file={doc} onFile={setDoc} required />
          <Drop icon="🖋" title="Signature page photo (optional)" hint="PNG or JPG. We check whether it is signed and readable." accept=".png,.jpg,.jpeg" file={img} onFile={setImg} />
        </div>
        <div className="actions">
          <button type="submit" className="btn primary" disabled={busy || !doc}>{busy ? "Uploading…" : "Analyse contract"}</button>
          <p className="error" role="alert">{error}</p>
        </div>
      </form>
    </section>
  );
}
