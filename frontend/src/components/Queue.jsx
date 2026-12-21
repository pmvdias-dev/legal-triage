import { useEffect, useState } from "react";
import { listQueue } from "../api.js";

const tone = { approve: "ok", review: "warn", escalate: "bad" };
const words = { approve: "Approve", review: "Needs review", escalate: "Escalate" };

export default function Queue({ onOpen }) {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => { listQueue().then(setRows).catch((e) => setError(e.message)); }, []);

  return (
    <section>
      <h2>Review queue</h2>
      <p className="lead">Contracts that need a person to decide.</p>
      <p className="error" role="alert">{error}</p>
      {rows && rows.length === 0 && (
        <div className="empty"><span className="icon" aria-hidden="true">🎉</span>Nothing is waiting. New contracts that need a decision will appear here.</div>
      )}
      {rows && rows.length > 0 && (
        <div className="tablewrap">
          <table>
            <thead><tr><th>File</th><th>Recommendation</th><th>Added</th><th><span className="sr">Action</span></th></tr></thead>
            <tbody>
              {rows.map((j) => (
                <tr key={j.id}>
                  <td><b>{j.filename}</b></td>
                  <td>{j.recommendation ? <span className={`chip ${tone[j.recommendation] || ""}`}>{words[j.recommendation] || j.recommendation}</span> : <span className="detail">{j.status}</span>}</td>
                  <td className="detail">{j.created_at}</td>
                  <td><button className="btn small" onClick={() => onOpen(j.id)}>Open</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
