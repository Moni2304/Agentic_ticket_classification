import { useEffect, useState } from "react";
import { api } from "../api";

export default function TicketHistory() {
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    api
      .history()
      .then(setTickets)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="panel">
      <div className="panel-header">
        <span className="eyebrow">Knowledge base</span>
        <h2>Closed tickets the agent retrieves from</h2>
      </div>

      {error && <p className="error-text">{error}</p>}
      {loading && <p className="empty-state">Loading…</p>}

      <ul className="history-list">
        {tickets.map((t) => (
          <li key={t.id} className="history-item">
            <div className="queue-item-head">
              <span className="mono">{t.id}</span>
              <span className="badge">{t.category}</span>
            </div>
            <div className="queue-item-subject">{t.subject}</div>
            <p className="history-resolution">{t.resolution}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}
