import { useEffect, useState } from "react";
import { api, type ApiKey } from "../api";
import { useAuth } from "../auth";

type ProbeResult = {
  status: number;
  body: unknown;
  headers: {
    limit: string | null;
    remaining: string | null;
    reset: string | null;
  };
};

export function PlaygroundPage() {
  const { token } = useAuth();
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [rawKey, setRawKey] = useState("");
  const [result, setResult] = useState<ProbeResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token) return;
    api
      .listKeys(token)
      .then((list) => setKeys(list.filter((k) => k.active)))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load keys"));
  }, [token]);

  async function run(kind: "hello" | "heavy") {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const res =
        kind === "hello" ? await api.protectedHello(rawKey) : await api.protectedHeavy(rawKey);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Live probe</p>
          <h1>Playground</h1>
          <p className="muted">
            Paste a raw API key and hit protected endpoints. Watch rate-limit headers update.
          </p>
        </div>
      </header>

      <section className="panel">
        <label className="stack-label">
          Raw API key
          <input
            className="mono"
            placeholder="rs_<uuid>.<token>"
            value={rawKey}
            onChange={(e) => setRawKey(e.target.value)}
          />
        </label>
        {keys.length > 0 && (
          <p className="hint">
            Tip: create a key on the API keys page, copy it once, then paste it here.
          </p>
        )}
        <div className="cta-row">
          <button
            type="button"
            className="btn btn-primary"
            disabled={!rawKey || busy}
            onClick={() => run("hello")}
          >
            GET /protected/hello
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            disabled={!rawKey || busy}
            onClick={() => run("heavy")}
          >
            GET /protected/heavy
          </button>
        </div>
      </section>

      {error && <p className="form-error">{error}</p>}

      {result && (
        <section className="panel result-panel">
          <div className="panel-head">
            <h2>Response</h2>
            <span className={result.status < 400 ? "status-on" : "status-off"}>
              {result.status}
            </span>
          </div>
          <div className="header-chips">
            <span>Limit {result.headers.limit ?? "—"}</span>
            <span>Remaining {result.headers.remaining ?? "—"}</span>
            <span>Reset {result.headers.reset ?? "—"}</span>
          </div>
          <pre>{JSON.stringify(result.body, null, 2)}</pre>
        </section>
      )}
    </div>
  );
}
