import { useEffect, useState } from "react";
import { getJob, review } from "../api.js";

const VERDICT = {
  approve: { mark: "✅", big: "Approve", line: "No problems were found against your playbook." },
  review: { mark: "⚠️", big: "Needs review", line: "A person should look at this before it is signed." },
  escalate: { mark: "🛑", big: "Escalate", line: "This could not be settled automatically. Send it to a person." },
};

const pct = (c) => (typeof c === "number" && c <= 1 ? `${Math.round(c * 100)}%` : String(c));
const chipFor = (status) => (/ok|support|match|compl/i.test(status) ? "ok" : /conflict|violat|breach|fail|risk/i.test(status) ? "bad" : "warn");

function Panel({ items, empty, tone }) {
  if (!items.length) return <div className="panel none">{empty}</div>;
  return <div className={`panel ${tone || ""}`}><ul>{items.map((t, i) => <li key={i}>{t}</li>)}</ul></div>;
}

export default function Result({ jobId, onDecided }) {
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const [comment, setComment] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => { getJob(jobId).then(setJob).catch((e) => setError(e.message)); }, [jobId]);

  async function decide(decision) {
    setSaving(true);
    try { await review(jobId, decision, comment); onDecided(); } catch (e) { setError(e.message); setSaving(false); }
  }

  if (error && !job) return <section><p className="error" role="alert">{error}</p></section>;
  if (!job) return <section><p className="detail">Loading the report…</p></section>;
  const rep = job.report;
  if (!rep) return <section><p className="error">There is no report for this document yet (status: {job.status}).</p></section>;
  const esc = rep.escalation;
  const v = VERDICT[rep.recommendation] || VERDICT.review;

  // React escapes all text rendered as children, so model/document text cannot inject markup.
  return (
    <section>
      <p className="detail">Report for</p>
      <h2>{job.filename}</h2>

      <div className={`verdict ${rep.recommendation}`}>
        <span className="mark" aria-hidden="true">{v.mark}</span>
        <div>
          <div className="big">{v.big}</div>
          <p>{v.line}</p>
          <div className="meta">
            <span className="chip">Confidence {pct(rep.confidence)}</span>
            <span className="chip">{String(rep.doc_type).replace(/_/g, " ")}</span>
            {rep.routing?.department && <span className="chip">Route to {rep.routing.department}</span>}
          </div>
        </div>
      </div>

      <h3>Summary</h3>
      <p>{rep.summary}</p>

      <h3>Why a person should look</h3>
      <Panel items={rep.review_reasons} empty="Nothing flagged." />

      {esc && (<>
        <h3>Escalation</h3>
        <div className="panel bad"><b>{esc.reason}</b>: {esc.note}</div>
        {esc.queries_tried.length > 0 && <p className="detail" style={{ marginTop: 10 }}>Searches tried: {esc.queries_tried.join(" · ")}</p>}
        {esc.rejected_draft && <p className="detail">A draft exists, but it was not accepted because its claims were not supported.</p>}
      </>)}

      <h3>Findings</h3>
      {rep.findings.length === 0 ? <div className="panel none">No findings.</div> : rep.findings.map((f, i) => (
        <div className="finding" key={i}>
          <div className="stmt">{f.statement}</div>
          <div className="row">
            <span className={`chip ${chipFor(f.status)}`}>{f.status}</span>
            <span>Playbook: <b>{f.source_doc_id || "none"}</b></span>
          </div>
          {f.contract_quote && <blockquote>{f.contract_quote}</blockquote>}
        </div>
      ))}

      <h3>Sources used</h3>
      <Panel items={rep.sources_used} empty="No playbook sources were used." />

      <h3>What we could not determine</h3>
      <Panel items={[...rep.not_covered.map((x) => `The playbook says nothing about: ${x}`), ...rep.missing_information.map((x) => `Missing from the document: ${x}`)]} empty="Nothing flagged." />

      <h3>Signature page</h3>
      {rep.image_findings
        ? <div className="meta" style={{ marginTop: 0 }}>
            <span className={`chip ${rep.image_findings.signed ? "ok" : "bad"}`}>{rep.image_findings.signed ? "Signed" : "Not signed"}</span>
            <span className={`chip ${rep.image_findings.legible ? "ok" : "warn"}`}>{rep.image_findings.legible ? "Readable" : "Hard to read"}</span>
            <span className="chip">Confidence {pct(rep.image_findings.confidence)}</span>
            {rep.image_findings.notes && <span className="detail" style={{ width: "100%" }}>{rep.image_findings.notes}</span>}
          </div>
        : <div className="panel none">No photo was provided.</div>}

      <h3>Your decision</h3>
      <div className="decide">
        <label htmlFor="comment">Comment (optional)</label>
        <textarea id="comment" value={comment} onChange={(e) => setComment(e.target.value)} placeholder="Why did you decide this?" />
        <div className="row-actions">
          <button className="btn primary" disabled={saving} onClick={() => decide("approved")}>Approve</button>
          <button className="btn danger" disabled={saving} onClick={() => decide("rejected")}>Reject</button>
        </div>
        <p className="error" role="alert">{error}</p>
      </div>
    </section>
  );
}
