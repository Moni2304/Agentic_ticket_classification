import { useEffect, useState } from "react";
import { api } from "../api";

export default function EngineerQueue() {
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await api.engineerQueue();
      setTickets(data.sort((a, b) => (a.created_at < b.created_at ? 1 : -1)));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="panel">
      <div className="panel-header row">
        <div>
          <span className="eyebrow">Engineer queue</span>
          <h2>Escalated tickets</h2>
        </div>
        <button className="btn-secondary" onClick={load} disabled={loading}>
          {loading ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      {error && <p className="error-text">{error}</p>}

      {!loading && tickets.length === 0 && (
        <p className="empty-state">Nothing escalated yet. Routed tickets will show up here.</p>
      )}

      <ul className="queue-list">
        {tickets.map((t) => (
          <li key={t.ticket_id} className="queue-item">
            <div className="queue-item-head">
              <span className="mono">{t.ticket_id}</span>
              <span className={`badge priority-${t.priority}`}>{t.priority}</span>
              <span className="badge">{t.category}</span>
            </div>
            <div className="queue-item-subject">{t.subject}</div>
            <p className="queue-item-desc">{t.description}</p>
            <div className="queue-item-reason">
              <strong>Agent reasoning:</strong> {t.routing_reason}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
