import NavLinks, { MeLinks } from "@/components/NavLinks";
import { APP_NAME } from "@/lib/brand";

export const metadata = { title: `Privacy - ${APP_NAME}` };

export default function PrivacyPage() {
  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· privacy</span>
        </h1>
        <NavLinks />
      </header>
      <MeLinks />
      <main className="onboard-shell">
        <article className="onboard-card prose">
          <h2>Privacy, in plain words</h2>
          <p>
            {APP_NAME} doesn&apos;t sell data, show tracking ads, or use analytics
            cookies.
          </p>

          <h3>What we store</h3>
          <ul>
            <li>
              <strong>Your learning:</strong> what you said to Kai and Kai&apos;s replies (as text),
              corrections, your review cards and their schedule, stories you created, your level
              and goals, a short profile Kai writes so it remembers your interests, which
              sounds you practised, the lessons you finished (when, your score, and how many
              lines you had explained), and the talks you heard in Listen (when, and how many lines
              you asked about).
            </li>
            <li>
              <strong>Your account:</strong> a username, if you choose one, and your password and
              recovery code - both only as one-way hashes (Argon2id), so nobody can read them.
            </li>
            <li>
              <strong>A session cookie</strong> that keeps you signed in. It is the only cookie,
              and it is needed for the app to work.
            </li>
            <li>
              <strong>Anki decks you bring:</strong> their words, pictures and sounds, for you alone. The deck
              file itself is deleted as soon as its cards are added, or after a few hours if you don&apos;t add them.
            </li>
            <li>
              <strong>On your own device:</strong> the lessons you save for offline and the cards of the next days, with their
              sounds, and what you finish or answer without a connection, until it is sent to your account.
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

          <h3>Whose voices you hear</h3>
          <p>
            Computer voices, made on our servers. The Spanish of Spain is built on the{" "}
            <a href="https://datashare.ed.ac.uk/handle/10283/574">Sharvard corpus</a> (University of Edinburgh,{" "}
            <a href="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a>) and on{" "}
            <a href="https://www.openslr.org/109/">Hi-Fi TTS</a> (
            <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>), through Piper. The Latin American lines
            of the course speak like two volunteers in{" "}
            <a href="https://www.openslr.org/72/">Google&apos;s recordings from Colombia</a> (
            <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>), made with Qwen3-TTS (Apache
            2.0). The others are Kokoro voices (Apache 2.0).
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
