import { useEffect, useState } from "react";
import {
  api,
  type AnalyticsOverview,
  type EndpointStats,
  type RateLimitedStats,
} from "../api";
import { useAuth } from "../auth";

const ranges = ["1h", "24h", "7d"] as const;

export function AnalyticsPage() {
  const { token } = useAuth();
  const [range, setRange] = useState<(typeof ranges)[number]>("24h");
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [endpoints, setEndpoints] = useState<EndpointStats[]>([]);
  const [rateLimited, setRateLimited] = useState<RateLimitedStats[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    setError("");
    Promise.all([
      api.overview(token, range),
      api.endpoints(token, range),
      api.rateLimited(token, range),
    ])
      .then(([o, e, r]) => {
        setOverview(o);
        setEndpoints(e);
        setRateLimited(r);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load analytics"))
      .finally(() => setLoading(false));
  }, [token, range]);

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Signals</p>
          <h1>Analytics</h1>
          <p className="muted">Scoped to traffic from your API keys.</p>
        </div>
        <div className="range-toggle">
          {ranges.map((r) => (
            <button
              key={r}
              type="button"
              className={r === range ? "btn btn-primary btn-sm" : "btn btn-ghost btn-sm"}
              onClick={() => setRange(r)}
            >
              {r}
            </button>
          ))}
        </div>
      </header>

      {error && <p className="form-error">{error}</p>}
      {loading && <p className="muted">Loading…</p>}

      {!loading && overview && (
        <>
          <div className="metric-grid">
            <article className="metric">
              <span>Total requests</span>
              <strong>{overview.total_requests}</strong>
            </article>
            <article className="metric">
              <span>Errors</span>
              <strong>{overview.total_errors}</strong>
            </article>
            <article className="metric">
              <span>Rate limited</span>
              <strong>{overview.total_rate_limited}</strong>
            </article>
            <article className="metric">
              <span>Avg response</span>
              <strong>{overview.avg_response_ms.toFixed(1)} ms</strong>
            </article>
          </div>

          <section className="panel">
            <h2>Per endpoint</h2>
            {endpoints.length === 0 ? (
              <p className="muted">No endpoint traffic in this window.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Path</th>
                      <th>Count</th>
                      <th>Errors</th>
                      <th>Avg ms</th>
                    </tr>
                  </thead>
                  <tbody>
                    {endpoints.map((row) => (
                      <tr key={row.path}>
                        <td className="mono">{row.path}</td>
                        <td>{row.count}</td>
                        <td>{row.error_count}</td>
                        <td>{row.avg_response_ms.toFixed(1)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="panel">
            <h2>Rate limited by key</h2>
            {rateLimited.length === 0 ? (
              <p className="muted">No 429s in this window.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Key</th>
                      <th>Count</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rateLimited.map((row, idx) => (
                      <tr key={`${row.api_key_id}-${idx}`}>
                        <td>{row.api_key_name || row.api_key_id || "Unknown"}</td>
                        <td>{row.count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
