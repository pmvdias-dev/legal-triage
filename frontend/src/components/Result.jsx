import { useEffect, useState } from "react";
import { getJob, review } from "../api.js";

function Panel({ items, empty }) {
  if (!items.length) return <div className="panel none">{empty}</div>;
  return <div className="panel"><ul>{items.map((t, i) => <li key={i}>{t}</li>)}</ul></div>;
}

export default function Result({ jobId, onDecided }) {
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => { getJob(jobId).then(setJob).catch((e) => setError(e.message)); }, [jobId]);

  async function decide(decision) {
    const comment = window.prompt("Comment (optional)") || "";
    try { await review(jobId, decision, comment); onDecided(); } catch (e) { setError(e.message); }
  }

  if (error) return <section><p className="error">{error}</p></section>;
  if (!job) return <section>Loading…</section>;
  const rep = job.report;
  if (!rep) return <section><p className="error">No report available (status: {job.status}).</p></section>;
  const esc = rep.escalation;

  // React escapes all text rendered as children, so model/document text cannot inject markup.
  return (
    <section>
      <h2>{job.filename}</h2>
      <span className={`badge ${rep.recommendation}`}>{rep.recommendation.toUpperCase()}</span>
      <span> confidence {rep.confidence} | {rep.doc_type} | {rep.routing?.department || ""}</span>
      <p>{rep.summary}</p>

      <h3>Why this needs review</h3>
      <Panel items={rep.review_reasons} empty="No review reasons." />

      {esc && (<>
        <h3>Escalation</h3>
        <div className="panel">{esc.reason}: {esc.note}</div>
        {esc.queries_tried.length > 0 && <p>Searches tried: {esc.queries_tried.join(" | ")}</p>}
        {esc.rejected_draft && <p>A draft exists but was NOT accepted (shown to reviewers via the API only).</p>}
      </>)}

      <h3>Findings</h3>
      {rep.findings.length === 0 ? <div className="panel none">None.</div> : (
        <table>
          <thead><tr><th>Statement</th><th>Playbook source</th><th>Contract quote</th><th>Status</th></tr></thead>
          <tbody>{rep.findings.map((f, i) => (
            <tr key={i}><td>{f.statement}</td><td>{f.source_doc_id || "—"}</td><td>{f.contract_quote || "—"}</td><td>{f.status}</td></tr>
          ))}</tbody>
        </table>
      )}

      <h3>Sources used</h3>
      <Panel items={rep.sources_used} empty="No playbook sources were used." />
      <h3>What we could not determine</h3>
      <Panel items={[...rep.not_covered.map((x) => `Playbook silent on: ${x}`), ...rep.missing_information.map((x) => `Missing in document: ${x}`)]} empty="Nothing flagged." />

      <h3>Signature image</h3>
      {rep.image_findings
        ? <p>signed: {String(rep.image_findings.signed)}, legible: {String(rep.image_findings.legible)}, confidence: {rep.image_findings.confidence}. {rep.image_findings.notes}</p>
        : <div className="panel none">No image provided or analysed.</div>}

      <h3>Human decision</h3>
      <button className="primary" onClick={() => decide("approved")}>Approve</button>{" "}
      <button onClick={() => decide("rejected")}>Reject</button>
    </section>
  );
}
