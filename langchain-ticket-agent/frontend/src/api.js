const BASE = "/api";

async function request(path, options) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  submitTicket: (payload) =>
    request("/tickets", { method: "POST", body: JSON.stringify(payload) }),
  listTickets: () => request("/tickets"),
  engineerQueue: () => request("/tickets/engineer-queue"),
  resolvedTickets: () => request("/tickets/resolved"),
  history: () => request("/tickets/history"),
};
