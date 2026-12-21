"use client";

import { useEffect, useState } from "react";
import NavLinks from "@/components/NavLinks";
import { api, errorText, getMe } from "@/lib/api";
import type { Me } from "@/lib/types";
import { APP_NAME } from "@/lib/brand";

export default function LoginPage() {
  const [me, setMe] = useState<Me | null>(null);
  const [mode, setMode] = useState<"login" | "recover">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [newCode, setNewCode] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getMe().then(setMe).catch(() => undefined);
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const resp =
        mode === "login"
          ? await api("/api/auth/login", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ username, password }),
            })
          : await api("/api/auth/recover", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ username, recovery_code: code, password }),
            });
      if (!resp.ok) {
        setError(await errorText(resp));
        return;
      }
      const data: Me = await resp.json();
      await getMe(true);
      localStorage.removeItem("lm_level"); // the account's own level applies
      if (data.recovery_code) setNewCode(data.recovery_code);
      else window.location.href = "/";
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· sign in</span>
        </h1>
        <NavLinks />
      </header>
      <main className="onboard-shell">
        <section className="onboard-card account-card">
          {newCode ? (
            <>
              <h2>Your new recovery code</h2>
              <p>
                Your password is changed and every other device is signed out. Your old recovery
                code no longer works - save this one. It is shown only once.
              </p>
              <p className="recovery-code">{newCode}</p>
              <label className="check">
                <input type="checkbox" checked={saved} onChange={(e) => setSaved(e.target.checked)} />{" "}
                I&apos;ve saved it somewhere safe
              </label>
              <button className="primary" disabled={!saved} onClick={() => (window.location.href = "/")}>
                Continue
              </button>
            </>
          ) : (
            <>
              <div className="tabs" role="tablist">
                <button
                  role="tab"
                  aria-selected={mode === "login"}
                  className={mode === "login" ? "tab active" : "tab"}
                  onClick={() => setMode("login")}
                >
                  Sign in
                </button>
                <button
                  role="tab"
                  aria-selected={mode === "recover"}
                  className={mode === "recover" ? "tab active" : "tab"}
                  onClick={() => setMode("recover")}
                >
                  Forgot password
                </button>
              </div>
              {me?.is_guest && me.has_data && (
                <p className="notice">
                  You have practice saved as a guest on this browser. Signing in to another account
                  leaves it behind - to keep it, <a href="/account">create an account</a> first.
                </p>
              )}
              {me?.mode === "single" && (
                <p className="notice">This server runs for a single learner - no sign-in needed.</p>
              )}
              <form onSubmit={submit} className="stack">
                <label>
                  Username
                  <input
                    type="text"
                    autoComplete="username"
                    value={username}
                    required
                    onChange={(e) => setUsername(e.target.value)}
                  />
                </label>
                {mode === "recover" && (
                  <label>
                    Recovery code
                    <input
                      type="text"
                      autoComplete="off"
                      placeholder="xxxx-xxxx-xxxx-xxxx"
                      value={code}
                      required
                      onChange={(e) => setCode(e.target.value)}
                    />
                  </label>
                )}
                <label>
                  {mode === "login" ? "Password" : "New password (at least 8 characters)"}
                  <input
                    type="password"
                    autoComplete={mode === "login" ? "current-password" : "new-password"}
                    value={password}
                    minLength={mode === "login" ? undefined : 8}
                    required
                    onChange={(e) => setPassword(e.target.value)}
                  />
                </label>
                {error && <p className="error-text" role="alert">{error}</p>}
                <button className="primary" disabled={busy}>
                  {mode === "login" ? "Sign in" : "Set new password"}
                </button>
              </form>
              <p className="muted">
                New here? You don&apos;t need an account to start - just <a href="/">start learning</a>.
              </p>
            </>
          )}
        </section>
      </main>
    </>
  );
}
