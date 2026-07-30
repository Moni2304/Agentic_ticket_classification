import { useState } from "react";

const EXAMPLES = [
  {
    label: "Likely auto-resolvable",
    subject: "VPN keeps disconnecting every 10 minutes",
    description:
      "My GlobalProtect VPN drops the connection roughly every 10 minutes while I'm working from home on Windows 11. I have to manually reconnect each time.",
  },
  {
    label: "Likely needs an engineer",
    subject: "Production database cluster silently dropping writes",
    description:
      "Since last night's deploy, we're seeing intermittent writes to the orders table that never persist -- no errors logged. This looks like it could be a replication or connection-pool issue in prod.",
  },
];

export default function TicketForm({ onSubmit, submitting }) {
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [submittedBy, setSubmittedBy] = useState("");

  function fillExample(ex) {
    setSubject(ex.subject);
    setDescription(ex.description);
  }

  function handleSubmit(e) {
    e.preventDefault();
    if (!subject.trim() || !description.trim()) return;
    onSubmit({ subject, description, submitted_by: submittedBy || "anonymous" });
  }

  return (
    <form className="panel ticket-form" onSubmit={handleSubmit}>
      <div className="panel-header">
        <span className="eyebrow">01 / Intake</span>
        <h2>File a new ticket</h2>
      </div>

      <label className="field">
        <span>Subject</span>
        <input
          value={subject}
          onChange={(e) => setSubject(e.target.value)}
          placeholder="Short summary of the issue"
          disabled={submitting}
        />
      </label>

      <label className="field">
        <span>Description</span>
        <textarea
          rows={5}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="What's happening, when it started, what you've already tried..."
          disabled={submitting}
        />
      </label>

      <label className="field">
        <span>Submitted by (optional)</span>
        <input
          value={submittedBy}
          onChange={(e) => setSubmittedBy(e.target.value)}
          placeholder="you@company.com"
          disabled={submitting}
        />
      </label>

      <div className="example-row">
        <span className="example-label">Try:</span>
        {EXAMPLES.map((ex) => (
          <button
            type="button"
            key={ex.label}
            className="chip"
            onClick={() => fillExample(ex)}
            disabled={submitting}
          >
            {ex.label}
          </button>
        ))}
      </div>

      <button type="submit" className="btn-primary" disabled={submitting}>
        {submitting ? "Triaging…" : "Submit ticket to agent"}
      </button>
    </form>
  );
}
