import { coursePath, type CourseCode } from "@/lib/course";

/** Shown in place of anything that needs Kai, when Kai can't answer (`later`: not in the app yet). */
export default function KaiAway({ lang, what, later }: { lang: CourseCode; what: string; later: boolean }) {
  return (
    <section className="kai-away" role="status">
      <h2>{later ? "Talking with Kai comes later" : "Kai is away right now"}</h2>
      <p>
        {later
          ? "Kai will be your language partner for free conversation. Until Kai is quick enough to be fun, practise with the people in the stories: they ask, you answer out loud."
          : `${what} Everything else works as usual.`}
      </p>
      <p>
        <a className="button primary" href={coursePath(lang, later ? "/read" : "/")}>
          {later ? "Open Stories" : "Go to your next lesson"}
        </a>
      </p>
    </section>
  );
}
