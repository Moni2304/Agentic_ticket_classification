import { useState } from "react";
import TicketForm from "./components/TicketForm.jsx";
import TicketResult from "./components/TicketResult.jsx";
import EngineerQueue from "./components/EngineerQueue.jsx";
import TicketHistory from "./components/TicketHistory.jsx";
import { api } from "./api";

const TABS = [
  { key: "new", label: "New ticket" },
  { key: "queue", label: "Engineer queue" },
  { key: "kb", label: "Knowledge base" },
];

export default function App() {
  const [tab, setTab] = useState("new");
  const [result, setResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(payload) {
    setSubmitting(true);
    setError(null);
    setResult(null);
    try {
      const data = await api.submitTicket(payload);
      setResult(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark">⌁</span>
          <div>
            <h1>Triage Console</h1>
            <p>LangChain agent · closed-ticket RAG · MCP-backed ticketing system</p>
          </div>
        </div>
        <nav className="tabs">
          {TABS.map((t) => (
            <button
              key={t.key}
              className={`tab ${tab === t.key ? "active" : ""}`}
              onClick={() => setTab(t.key)}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>

      <main className="app-main">
        {tab === "new" && (
          <div className="two-col">
            <TicketForm onSubmit={handleSubmit} submitting={submitting} />
            <div className="result-slot">
              {error && <p className="error-text panel">{error}</p>}
              {!error && !result && !submitting && (
                <div className="panel placeholder">
                  <span className="eyebrow">02 / Agent decision</span>
                  <p className="empty-state">
                    Submit a ticket to watch the agent classify it, search closed-ticket
                    history, and either resolve it or route it to an engineer.
                  </p>
                </div>
              )}
              {submitting && (
                <div className="panel placeholder">
                  <span className="eyebrow">02 / Agent decision</span>
                  <p className="empty-state">Agent is classifying and searching history…</p>
                </div>
              )}
              {result && <TicketResult result={result} />}
            </div>
          </div>
        )}

        {tab === "queue" && <EngineerQueue />}
        {tab === "kb" && <TicketHistory />}
      </main>
    </div>
  );
}
