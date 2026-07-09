import { Link } from "react-router-dom";
import { useAuth } from "../auth";

export function LandingPage() {
  const { token } = useAuth();

  return (
    <div className="landing">
      <div className="landing-atmosphere" aria-hidden="true" />
      <header className="landing-nav">
        <span className="brand-mark">RateShield</span>
        <div className="landing-nav-actions">
          {token ? (
            <Link className="btn btn-primary" to="/app">
              Open console
            </Link>
          ) : (
            <>
              <Link className="btn btn-ghost" to="/login">
                Sign in
              </Link>
              <Link className="btn btn-primary" to="/signup">
                Create account
              </Link>
            </>
          )}
        </div>
      </header>

      <main className="landing-hero">
        <p className="brand-wordmark">RateShield</p>
        <h1>API access with a pulse you can feel.</h1>
        <p className="lede">
          Issue keys, watch rate limits breathe, and read request analytics without leaving the
          console.
        </p>
        <div className="cta-row">
          <Link className="btn btn-primary btn-lg" to={token ? "/app" : "/signup"}>
            {token ? "Enter console" : "Start free"}
          </Link>
          <Link className="btn btn-ghost btn-lg" to="/login">
            I already have an account
          </Link>
        </div>
      </main>

      <section className="landing-strip">
        <div>
          <h2>Keys you own</h2>
          <p>Create, rotate, and revoke per account — secrets shown once, then gone.</p>
        </div>
        <div>
          <h2>Limits that speak</h2>
          <p>Fixed-window Redis limits with headers you can inspect in the playground.</p>
        </div>
        <div>
          <h2>Traffic, clarified</h2>
          <p>Overview, per-endpoint, and rate-limit spikes scoped to your keys.</p>
        </div>
      </section>
    </div>
  );
}
