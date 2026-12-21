import NavLinks, { MeLinks } from "@/components/NavLinks";

export const metadata = { title: "Privacy - LanguageMaster" };

export default function PrivacyPage() {
  return (
    <>
      <header className="topbar">
        <h1>
          LanguageMaster <span>· privacy</span>
        </h1>
        <NavLinks />
      </header>
      <MeLinks />
      <main className="onboard-shell">
        <article className="onboard-card prose">
          <h2>Privacy, in plain words</h2>
          <p>
            LanguageMaster is free and funded by donations. It doesn&apos;t sell data, show
            tracking ads, or use analytics cookies.
          </p>

          <h3>What we store</h3>
          <ul>
            <li>
              <strong>Your learning:</strong> what you said to Kai and Kai&apos;s replies (as text),
              corrections, your review cards and their schedule, stories you created, your level
              and goals, a short profile Kai writes so it remembers your interests, and which
              sounds you practised.
            </li>
            <li>
              <strong>Your account:</strong> a username, if you choose one, and your password and
              recovery code - both only as one-way hashes (Argon2id), so nobody can read them.
            </li>
            <li>
              <strong>A session cookie</strong> that keeps you signed in. It is the only cookie,
              and it is needed for the app to work.
            </li>
            <li>The date you last used the app, so unused guest accounts can be removed.</li>
          </ul>

          <h3>What we don&apos;t store</h3>
          <ul>
            <li>
              <strong>Your voice.</strong> Recordings are turned into text and then discarded;
              no audio is saved.
            </li>
            <li>
              Your email, real name, or IP address. (To stop abuse, the server counts recent
              requests per network address in memory for at most an hour; that count is never
              written to disk, and access logs are switched off.)
            </li>
          </ul>

          <h3>Who sees it</h3>
          <p>
            Your learning is processed by open-source AI models running on our own servers - not
            sent to an outside AI company.
          </p>

          <h3>Keeping and deleting</h3>
          <ul>
            <li>
              You can delete your account and everything above at any time on the{" "}
              <a href="/account">Account</a> page. It is erased immediately.
            </li>
            <li>
              Guest accounts (no username) that aren&apos;t used for 180 days are deleted with
              their data.
            </li>
          </ul>
        </article>
      </main>
    </>
  );
}
