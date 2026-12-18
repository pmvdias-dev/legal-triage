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
        <h1>Legal Contract Triage</h1>
        <nav>
          <button className={view === "submit" ? "active" : ""} onClick={() => setView("submit")}>Analyse</button>
          <button className={view === "queue" ? "active" : ""} onClick={() => setView("queue")}>Review queue</button>
        </nav>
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
