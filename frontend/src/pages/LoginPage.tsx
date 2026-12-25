import { FormEvent, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ApiError, createSession, readCurrentSession } from "../api";
import { getToken, storeSession } from "../session";

export default function LoginPage() {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      return;
    }
    readCurrentSession()
      .then((session) => {
        storeSession(token, session.user);
        navigate("/", { replace: true });
      })
      .catch(() => {
        // Stay on the login page if the stored session is no longer valid.
      });
  }, [navigate]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const session = await createSession(username, password);
      storeSession(session.token, session.user);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create a session.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page">
      <section className="card stack" style={{ maxWidth: 420, margin: "48px auto" }}>
        <h1>Sign in</h1>
        <p className="muted">Use an account created by an administrator.</p>
        {error ? <div className="error">{error}</div> : null}
        <form className="stack" onSubmit={onSubmit}>
          <label>
            Username
            <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
            />
          </label>
          <button type="submit" disabled={busy}>
            {busy ? "Signing in..." : "Sign in"}
          </button>
        </form>
      </section>
    </main>
  );
}
