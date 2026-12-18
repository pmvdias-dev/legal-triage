import { useEffect, useState } from "react";
import { listQueue } from "../api.js";

export default function Queue({ onOpen }) {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => { listQueue().then(setRows).catch((e) => setError(e.message)); }, []);

  return (
    <section>
      <h2>Needs review</h2>
      <p className="error" role="alert">{error}</p>
      <table>
        <thead><tr><th>File</th><th>Status</th><th>Recommendation</th><th>When</th><th></th></tr></thead>
        <tbody>
          {rows && rows.length === 0 && <tr><td colSpan={5}>Nothing waiting for review.</td></tr>}
          {(rows || []).map((j) => (
            <tr key={j.id}>
              <td>{j.filename}</td><td>{j.status}</td><td>{j.recommendation || "—"}</td><td>{j.created_at}</td>
              <td><button onClick={() => onOpen(j.id)}>Open</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
