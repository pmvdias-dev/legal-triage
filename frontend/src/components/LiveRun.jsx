import { useEffect, useState } from "react";
import { watchJob } from "../api.js";

function summarise(node, out) {
  switch (node) {
    case "extract": return out.extraction ? `type=${out.extraction.doc_type}, confidence=${out.extraction.confidence}` : (out.error || "");
    case "agent_tools": return "tools: " + ((out.tool_calls || []).map((c) => c.tool).join(", ") || "none");
    case "write_query": return `query: "${out.query}"`;
    case "retrieve": return "top docs: " + (out.retrieved || []).map((d) => `${d.doc_id} (${d.score})`).join(", ");
    case "grade_docs": return `kept ${(out.kept_docs || []).length}: ${(out.kept_docs || []).map((d) => d.doc_id).join(", ")}` + (out.doc_feedback ? ` | feedback: ${out.doc_feedback}` : "");
    case "draft": return out.draft ? `${out.draft.findings.length} findings` : "invalid draft";
    case "check_grounded": return out.grounded ? "GROUNDED" : "NOT GROUNDED: " + (out.grounding_feedback || "");
    case "finalize": return "recommendation: " + (out.final_report ? out.final_report.recommendation : "");
    case "escalate": return "escalated: " + (out.final_report?.escalation?.reason || "");
    default: return "";
  }
}

export default function LiveRun({ jobId, onDone }) {
  const [steps, setSteps] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => watchJob(jobId, {
    onNode: (s) => setSteps((prev) => [...prev, s]),
    onDone,
    onError: setError,
  }), [jobId]);   // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <section>
      <h2>Live run</h2>
      <ol>
        {steps.map((s, i) => (
          <li key={i}><strong>{s.node}</strong> <span className="detail">{summarise(s.node, s.output)}</span></li>
        ))}
      </ol>
      <p className="error" role="alert">{error}</p>
    </section>
  );
}
