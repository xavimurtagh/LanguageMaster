"use client";

import { useEffect, useState } from "react";
import NavLinks, { MeLinks } from "@/components/NavLinks";
import { api, errorText, getMe } from "@/lib/api";
import { forgetAll } from "@/lib/offline";
import type { Me } from "@/lib/types";
import { APP_NAME } from "@/lib/brand";

export default function AccountPage() {
  const [me, setMe] = useState<Me | null>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [code, setCode] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getMe(true)
      .then(setMe)
      .catch(() => setError(`Can't reach the ${APP_NAME} server - check your connection.`));
  }, []);

  /** Where to go once the account is saved (e.g. back to the Plus page). Only a
   * page of this app: a path like "/es/plus/", never another site. */
  function nextPage(): string | null {
    const next = new URLSearchParams(window.location.search).get("next");
    return next && /^\/(es|ja)\/[a-z/]*$/.test(next) ? next : null;
  }

  async function register(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (password !== confirm) {
      setError("The two passwords don't match.");
      return;
    }
    setBusy(true);
    try {
      const resp = await api("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      if (!resp.ok) {
        setError(await errorText(resp));
        return;
      }
      const data: Me = await resp.json();
      setCode(data.recovery_code ?? null);
      setMe(await getMe(true));
      setPassword("");
      setConfirm("");
    } finally {
      setBusy(false);
    }
  }

  async function signOut(everywhereElse: boolean) {
    setError(null);
    if (everywhereElse) {
      const resp = await api("/api/auth/logout-others", { method: "POST" });
      const data = await resp.json();
      setNotice(
        data.ended
          ? `Signed out on ${data.ended} other ${data.ended === 1 ? "device" : "devices"}.`
          : "You weren't signed in anywhere else.",
      );
      return;
    }
    await api("/api/auth/logout", { method: "POST" });
    setMe(await getMe(true)); // a fresh guest session
    setNotice("Signed out. You're a guest on this browser now.");
  }

  async function deleteAccount() {
    const ok = window.confirm(
      "Delete your account and everything Kai knows about you - every conversation, card, " +
        "text and recording result, in every language? This can't be undone.",
    );
    if (!ok) return;
    await api("/api/account", { method: "DELETE" });
    await forgetAll(); // the lessons saved on this device
    localStorage.removeItem("lm_level");
    setMe(await getMe(true));
    setNotice("Your account and all its data have been deleted.");
  }

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· your account</span>
        </h1>
        <NavLinks />
      </header>
      <MeLinks />
      <main className="onboard-shell">
        <section className="onboard-card account-card">
          {error && <p className="error-text" role="alert">{error}</p>}
          {notice && <p className="notice" role="status">{notice}</p>}
          {!me ? (
            <p className="muted">Loading…</p>
          ) : me.mode === "single" ? (
            <>
              <h2>Personal install</h2>
              <p>
                This server runs for a single learner, so there are no accounts or passwords.
                Everything is saved on this server.
              </p>
            </>
          ) : code ? (
            <>
              <h2>Save your recovery code</h2>
              <p>
                This is the <strong>only</strong> way back into your account if you forget your
                password - there's no email reset, because {APP_NAME} doesn't keep your email.
                It is shown only this once.
              </p>
              <p className="recovery-code" aria-label="Recovery code">
                {code}
              </p>
              <div className="row">
                <button onClick={() => navigator.clipboard?.writeText(code)}>Copy</button>
              </div>
              <label className="check">
                <input type="checkbox" checked={saved} onChange={(e) => setSaved(e.target.checked)} />{" "}
                I&apos;ve saved it somewhere safe (a password manager or on paper)
              </label>
              <button
                className="primary"
                disabled={!saved}
                onClick={() => {
                  const next = nextPage();
                  if (next) window.location.assign(next);
                  else setCode(null);
                }}
              >
                Done
              </button>
            </>
          ) : me.is_guest ? (
            <>
              <h2>You&apos;re learning as a guest</h2>
              <p>
                Your progress is saved for this browser. Add a username and password to keep it
                safe and continue on your other devices. <strong>No email needed.</strong>
              </p>
              <form onSubmit={register} className="stack">
                <label>
                  Username
                  <input
                    type="text"
                    autoComplete="username"
                    value={username}
                    minLength={3}
                    maxLength={30}
                    required
                    onChange={(e) => setUsername(e.target.value)}
                  />
                </label>
                <label>
                  Password (at least 8 characters)
                  <input
                    type="password"
                    autoComplete="new-password"
                    value={password}
                    minLength={8}
                    required
                    onChange={(e) => setPassword(e.target.value)}
                  />
                </label>
                <label>
                  Password again
                  <input
                    type="password"
                    autoComplete="new-password"
                    value={confirm}
                    minLength={8}
                    required
                    onChange={(e) => setConfirm(e.target.value)}
                  />
                </label>
                <button className="primary" disabled={busy}>
                  {busy ? "Creating…" : "Create my account"}
                </button>
              </form>
              <p className="muted">
                Already have an account? <a href="/login">Sign in</a>
              </p>
            </>
          ) : (
            <>
              <h2>Signed in as {me.username}</h2>
              <div className="stack">
                <button onClick={() => signOut(false)}>Sign out</button>
                <button onClick={() => signOut(true)}>Sign out on my other devices</button>
              </div>
            </>
          )}

          {me && me.mode === "accounts" && !code && (
            <div className="privacy account-danger">
              <h3>Your data</h3>
              <p className="muted">
                What {APP_NAME} stores and why: <a href="/privacy">privacy</a>. You can erase
                all of it, at any time.
              </p>
              <button className="danger" onClick={deleteAccount}>
                Delete my account and all my data
              </button>
            </div>
          )}
        </section>
      </main>
    </>
  );
}
