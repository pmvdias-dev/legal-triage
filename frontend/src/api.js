// All calls go to the same origin; the server is the authority on validation.
async function json(res) {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

export async function submitJob(document, image) {
  const fd = new FormData();
  fd.append("document", document);
  if (image) fd.append("image", image);
  return json(await fetch("/api/jobs", { method: "POST", body: fd }));
}

export async function getJob(id) {
  return json(await fetch(`/api/jobs/${id}`));
}

export async function listQueue() {
  return json(await fetch("/api/jobs?status=needs_review,escalated&unreviewed=true"));
}

export async function review(id, decision, comment) {
  return json(await fetch(`/api/jobs/${id}/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision, comment }),
  }));
}

// Server-Sent Events: calls onNode for each graph step, onDone when finished, onError on failure.
export function watchJob(id, { onNode, onDone, onError }) {
  const es = new EventSource(`/api/jobs/${id}/stream`);
  es.addEventListener("node", (e) => onNode(JSON.parse(e.data)));
  es.addEventListener("complete", () => { es.close(); onDone(); });
  es.addEventListener("error", (e) => {
    es.close();
    let msg = "The analysis failed.";
    try { msg = JSON.parse(e.data).message; } catch { /* connection error */ }
    onError(msg);
  });
  return () => es.close();
}
