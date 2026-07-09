import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type AnalyticsOverview, type ApiKey } from "../api";
import { useAuth } from "../auth";

export function OverviewPage() {
  const { token, user } = useAuth();
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) return;
    Promise.all([api.overview(token, "24h"), api.listKeys(token)])
      .then(([o, k]) => {
        setOverview(o);
        setKeys(k);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load"));
  }, [token]);

  const activeKeys = keys.filter((k) => k.active).length;

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Console</p>
          <h1>Hello, {user?.name?.split(" ")[0] || "builder"}</h1>
          <p className="muted">Your keys and traffic for the last 24 hours.</p>
        </div>
        <Link className="btn btn-primary" to="/app/keys">
          Manage keys
        </Link>
      </header>

      {error && <p className="form-error">{error}</p>}

      <div className="metric-grid">
        <article className="metric">
          <span>Requests</span>
          <strong>{overview?.total_requests ?? "—"}</strong>
        </article>
        <article className="metric">
          <span>Errors</span>
          <strong>{overview?.total_errors ?? "—"}</strong>
        </article>
        <article className="metric">
          <span>Rate limited</span>
          <strong>{overview?.total_rate_limited ?? "—"}</strong>
        </article>
        <article className="metric">
          <span>Avg response</span>
          <strong>
            {overview ? `${overview.avg_response_ms.toFixed(1)} ms` : "—"}
          </strong>
        </article>
      </div>

      <section className="panel">
        <div className="panel-head">
          <h2>Key inventory</h2>
          <span className="pill">{activeKeys} active</span>
        </div>
        {keys.length === 0 ? (
          <div className="empty">
            <p>No keys yet. Create one to start calling protected endpoints.</p>
            <Link className="btn btn-primary" to="/app/keys">
              Create your first key
            </Link>
          </div>
        ) : (
          <ul className="key-mini-list">
            {keys.slice(0, 5).map((key) => (
              <li key={key.id}>
                <span>{key.name}</span>
                <span className={key.active ? "status-on" : "status-off"}>
                  {key.active ? "Active" : "Revoked"}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
