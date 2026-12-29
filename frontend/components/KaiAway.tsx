import { coursePath, type CourseCode } from "@/lib/course";

/** Shown in place of anything that needs Kai, when Kai can't answer. */
export default function KaiAway({ lang, what }: { lang: CourseCode; what: string }) {
  return (
    <section className="kai-away" role="status">
      <h2>Kai is away right now</h2>
      <p>{what} Everything else works as usual.</p>
      <p>
        <a className="button primary" href={coursePath(lang)}>
          Go to your next lesson
        </a>
      </p>
    </section>
  );
}
