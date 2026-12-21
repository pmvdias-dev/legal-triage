import { useEffect, useState } from "react";
import { watchJob } from "../api.js";

const LABEL = {
  extract: "Reading the document",
  agent_tools: "Running checks",
  write_query: "Planning a playbook search",
  retrieve: "Searching the playbook",
  grade_docs: "Picking the useful sources",
  draft: "Drafting findings",
  check_grounded: "Checking every claim against its source",
  finalize: "Finishing the report",
  escalate: "Sending to a person",
  fail: "Could not process the document",
};

function summarise(node, out) {
  switch (node) {
    case "extract": return out.extraction ? `Looks like a ${String(out.extraction.doc_type).replace(/_/g, " ")} (confidence ${out.extraction.confidence})` : (out.error || "");
    case "agent_tools": return "Tools used: " + ((out.tool_calls || []).map((c) => c.tool).join(", ") || "none");
    case "write_query": return `Search: “${out.query}”`;
    case "retrieve": return "Found: " + (out.retrieved || []).map((d) => d.doc_id).join(", ");
    case "grade_docs": return `Kept ${(out.kept_docs || []).length}: ${(out.kept_docs || []).map((d) => d.doc_id).join(", ") || "none"}` + (out.doc_feedback ? `. ${out.doc_feedback}` : "");
    case "draft": return out.draft ? `${out.draft.findings.length} findings drafted` : "The draft was invalid";
    case "check_grounded": return out.grounded ? "Every claim is supported" : "Not supported: " + (out.grounding_feedback || "");
    case "finalize": return "Recommendation: " + (out.final_report ? out.final_report.recommendation : "");
    case "escalate": return out.final_report?.escalation?.reason || "";
    default: return "";
  }
}

export default function LiveRun({ jobId, onDone }) {
  const [steps, setSteps] = useState([]);
  const [error, setError] = useState("");
  const [finished, setFinished] = useState(false);

  useEffect(() => watchJob(jobId, {
    onNode: (s) => setSteps((prev) => [...prev, s]),
    onDone: () => { setFinished(true); onDone(); },
    onError: setError,
  }), [jobId]);   // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <section>
      <h2>Analysing your contract</h2>
      <p className="lead">This takes about half a minute. You can watch each step as it happens.</p>
      <ol className="steps" aria-live="polite">
        {steps.map((s, i) => (
          <li key={i} className={`step${s.node === "fail" ? " bad" : ""}`}>
            <span className="dot" aria-hidden="true">{s.node === "fail" ? "!" : "✓"}</span>
            <strong>{LABEL[s.node] || s.node}</strong>
            <span className="detail">{summarise(s.node, s.output)}</span>
          </li>
        ))}
        {!finished && !error && (
          <li className="step working"><span className="dot" aria-hidden="true"><span className="spin" /></span><strong>Working…</strong></li>
        )}
      </ol>
      <p className="error" role="alert">{error}</p>
    </section>
  );
}
