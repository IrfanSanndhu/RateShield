import { useEffect, useState, type FormEvent } from "react";
import { api, type ApiKey } from "../api";
import { useAuth } from "../auth";
import { ConfirmModal } from "../components/ConfirmModal";

type PendingAction =
  | { type: "revoke"; id: string; name: string }
  | { type: "rotate"; id: string; name: string }
  | null;

export function KeysPage() {
  const { token } = useAuth();
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);
  const [error, setError] = useState("");
  const [revealed, setRevealed] = useState<{ title: string; rawKey: string } | null>(null);
  const [pending, setPending] = useState<PendingAction>(null);
  const [copied, setCopied] = useState(false);

  async function refresh() {
    if (!token) return;
    const list = await api.listKeys(token);
    setKeys(list);
  }

  useEffect(() => {
    refresh().catch((err) => setError(err instanceof Error ? err.message : "Failed to load keys"));
  }, [token]);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    setBusy(true);
    setError("");
    try {
      const created = await api.createKey(token, name.trim());
      setName("");
      setRevealed({ title: "New key created", rawKey: created.raw_key || "" });
      setCopied(false);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    } finally {
      setBusy(false);
    }
  }

  async function runPendingAction() {
    if (!token || !pending) return;
    setActionBusy(true);
    setError("");
    try {
      if (pending.type === "revoke") {
        await api.revokeKey(token, pending.id);
      } else {
        const rotated = await api.rotateKey(token, pending.id);
        setRevealed({ title: "Key rotated", rawKey: rotated.raw_key });
        setCopied(false);
      }
      setPending(null);
      await refresh();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : pending.type === "revoke"
            ? "Revoke failed"
            : "Rotate failed",
      );
    } finally {
      setActionBusy(false);
    }
  }

  async function copyKey() {
    if (!revealed) return;
    await navigator.clipboard.writeText(revealed.rawKey);
    setCopied(true);
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Credentials</p>
          <h1>API keys</h1>
          <p className="muted">Create, rotate, and revoke keys for your integrations.</p>
        </div>
      </header>

      <section className="panel">
        <h2>Create a key</h2>
        <form className="inline-form" onSubmit={onCreate}>
          <input
            placeholder="e.g. production-mobile"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            maxLength={255}
          />
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? "Creating…" : "Create"}
          </button>
        </form>
      </section>

      {error && <p className="form-error">{error}</p>}

      {revealed && (
        <section className="reveal-banner">
          <div>
            <h2>{revealed.title}</h2>
            <p>Copy this now — it will not be shown again.</p>
            <code>{revealed.rawKey}</code>
          </div>
          <div className="reveal-actions">
            <button type="button" className="btn btn-primary" onClick={copyKey}>
              {copied ? "Copied" : "Copy"}
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => setRevealed(null)}>
              Dismiss
            </button>
          </div>
        </section>
      )}

      <section className="panel">
        <div className="panel-head">
          <h2>Your keys</h2>
          <span className="pill">{keys.length} total</span>
        </div>
        {keys.length === 0 ? (
          <p className="muted">No keys yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {keys.map((key) => (
                  <tr key={key.id}>
                    <td>
                      <strong>{key.name}</strong>
                      <div className="mono tiny">{key.id}</div>
                    </td>
                    <td>
                      <span className={key.active ? "status-on" : "status-off"}>
                        {key.active ? "Active" : "Revoked"}
                      </span>
                    </td>
                    <td>{new Date(key.created_at).toLocaleString()}</td>
                    <td className="row-actions">
                      {key.active && (
                        <>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() =>
                              setPending({ type: "rotate", id: key.id, name: key.name })
                            }
                          >
                            Rotate
                          </button>
                          <button
                            type="button"
                            className="btn btn-danger btn-sm"
                            onClick={() =>
                              setPending({ type: "revoke", id: key.id, name: key.name })
                            }
                          >
                            Revoke
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <ConfirmModal
        open={pending?.type === "revoke"}
        title="Revoke API key?"
        message={`“${pending?.name ?? "This key"}” will stop working immediately. This cannot be undone.`}
        confirmLabel="Revoke key"
        danger
        busy={actionBusy}
        onConfirm={runPendingAction}
        onCancel={() => {
          if (!actionBusy) setPending(null);
        }}
      />

      <ConfirmModal
        open={pending?.type === "rotate"}
        title="Rotate API key?"
        message={`“${pending?.name ?? "This key"}” will be revoked and replaced. You’ll get a new secret to copy once.`}
        confirmLabel="Rotate key"
        busy={actionBusy}
        onConfirm={runPendingAction}
        onCancel={() => {
          if (!actionBusy) setPending(null);
        }}
      />
    </div>
  );
}
