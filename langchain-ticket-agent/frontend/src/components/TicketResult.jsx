const STAGES = [
  { key: "classify_ticket", label: "Classify" },
  { key: "search_closed_tickets", label: "Match history" },
  { key: "decision", label: "Decide" },
  { key: "final", label: "Resolved / Routed" },
];

function stageStatus(trace, stageKey, resolved) {
  if (stageKey === "final") return resolved !== null ? "done" : "pending";
  if (stageKey === "decision") {
    const hasDraft = trace.includes("called `draft_resolution_from_history`");
    const hasRoute = trace.some((t) => t.includes("assign_to_engineer"));
    const hasClose = trace.some((t) => t.includes("close_ticket"));
    return hasDraft || hasRoute || hasClose ? "done" : "pending";
  }
  return trace.some((t) => t.includes(stageKey)) ? "done" : "pending";
}

function TriageLane({ trace, status }) {
  const resolved = status === "resolved" ? true : status === "routed_to_engineer" ? false : null;
  return (
    <div className="triage-lane">
      {STAGES.map((s, i) => {
        const st = stageStatus(trace, s.key, resolved);
        return (
          <div className="lane-stage" key={s.key}>
            <div className={`lane-node ${st}`}>
              <span>{String(i + 1).padStart(2, "0")}</span>
            </div>
            <span className="lane-label">{s.label}</span>
            {i < STAGES.length - 1 && <div className={`lane-connector ${st}`} />}
          </div>
        );
      })}
    </div>
  );
}

export default function TicketResult({ result }) {
  if (!result) return null;

  const resolved = result.status === "resolved";

  return (
    <div className="panel result-panel">
      <div className="panel-header">
        <span className="eyebrow">02 / Agent decision</span>
        <h2>
          <span className="mono">{result.ticket_id}</span>
        </h2>
      </div>

      <TriageLane trace={result.agent_trace} status={result.status} />

      <div className="badge-row">
        <span className="badge">{result.category}</span>
        <span className={`badge priority-${result.priority}`}>{result.priority} priority</span>
        <span className={`badge status-${result.status}`}>
          {resolved ? "Resolved by agent" : "Routed to engineer"}
        </span>
      </div>

      {resolved ? (
        <div className="resolution-block">
          <h3>Resolution sent to requester</h3>
          <p>{result.resolution}</p>
        </div>
      ) : (
        <div className="resolution-block routed">
          <h3>Why this needs an engineer</h3>
          <p>{result.routing_reason}</p>
        </div>
      )}

      {result.similar_tickets?.length > 0 && (
        <div className="similar-block">
          <h3>Closest historical tickets consulted</h3>
          <ul>
            {result.similar_tickets.map((t) => (
              <li key={t.id}>
                <div className="similar-head">
                  <span className="mono">{t.id}</span>
                  <span className="score">{Math.round(t.score * 100)}% match</span>
                </div>
                <div className="similar-subject">{t.subject}</div>
              </li>
            ))}
          </ul>
        </div>
      )}

      {result.agent_trace?.length > 0 && (
        <details className="trace-details">
          <summary>Agent tool-call trace</summary>
          <ol>
            {result.agent_trace.map((t, i) => (
              <li key={i} className="mono">
                {t}
              </li>
            ))}
          </ol>
        </details>
      )}
    </div>
  );
}
