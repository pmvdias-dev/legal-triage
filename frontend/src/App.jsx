import { useState } from "react";
import SubmitForm from "./components/SubmitForm.jsx";
import LiveRun from "./components/LiveRun.jsx";
import Result from "./components/Result.jsx";
import Queue from "./components/Queue.jsx";

// view: "submit" | "run" | "result" | "queue"
export default function App() {
  const [view, setView] = useState("submit");
  const [jobId, setJobId] = useState(null);

  const open = (id) => { setJobId(id); setView("result"); };

  return (
    <>
      <header>
        <div className="bar">
          <div className="brand">
            <div className="logo" aria-hidden="true">§</div>
            <div><strong>Contract Triage</strong><span>Check a contract against your playbook</span></div>
          </div>
          <nav aria-label="Main">
            <button className={view === "submit" ? "active" : ""} aria-current={view === "submit" ? "page" : undefined} onClick={() => setView("submit")}>New analysis</button>
            <button className={view === "queue" ? "active" : ""} aria-current={view === "queue" ? "page" : undefined} onClick={() => setView("queue")}>Review queue</button>
          </nav>
        </div>
      </header>
      <main>
        {view === "submit" && <SubmitForm onStarted={(id) => { setJobId(id); setView("run"); }} />}
        {view === "run" && <LiveRun key={jobId} jobId={jobId} onDone={() => setView("result")} />}
        {view === "result" && <Result key={jobId} jobId={jobId} onDecided={() => setView("queue")} />}
        {view === "queue" && <Queue onOpen={open} />}
      </main>
    </>
  );
}
