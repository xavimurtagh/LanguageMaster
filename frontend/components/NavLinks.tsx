"use client";

import { useParams, usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { COURSE_CODES, COURSES, type CourseCode, coursePath, isCourse, lastCourse } from "@/lib/course";
import Icon, { type IconName } from "./Icon";

/** The course the navigation points into: the page's own, or (on shared pages such as
 * Account) the last one used. */
function useNavCourse(): CourseCode {
  const params = useParams<{ lang?: string }>();
  const fromUrl = isCourse(params?.lang) ? params.lang : null;
  const [remembered, setRemembered] = useState<CourseCode | null>(null);
  useEffect(() => {
    if (!fromUrl) setRemembered(lastCourse());
  }, [fromUrl]);
  return fromUrl ?? remembered ?? "es";
}

/** The path without its trailing slash and course prefix: "/es/review/" -> "/review". */
function sectionOf(rawPath: string): string {
  const path = rawPath.replace(/\/$/, "") || "/";
  const m = path.match(/^\/([a-z]{2})(\/.*)?$/);
  return m && isCourse(m[1]) ? (m[2] ?? "/") : path;
}

function under(path: string, prefix: string): boolean {
  return path === prefix || path.startsWith(`${prefix}/`);
}

// Five sections, always labelled (recognition over recall). On phones this is a
// bottom tab bar in the thumb zone; on wider screens it sits in the top bar.
const TABS: { section: string; label: string; icon: IconName; also: string[] }[] = [
  { section: "/", label: "Learn", icon: "learn", also: ["/learn", "/talk", "/listen", "/phrasebook", "/grammar"] },
  { section: "/review", label: "Cards", icon: "review", also: ["/anki"] },
  { section: "/speak", label: "Speak", icon: "speak", also: ["/sounds"] },
  { section: "/read", label: "Stories", icon: "story", also: [] },
  { section: "/progress", label: "Me", icon: "me", also: ["/onboarding", "/account", "/login", "/privacy"] },
];

function isCurrent(section: string, tab: (typeof TABS)[number]): boolean {
  if (tab.section === "/" ? section === "/" : under(section, tab.section)) return true;
  return tab.also.some((p) => under(section, p));
}

// Sections that exist in every course, so switching course can keep you where you are.
const SHARED_SECTIONS = ["/review", "/listen", "/phrasebook", "/grammar", "/speak", "/talk", "/read", "/progress", "/onboarding", "/anki"];

function CourseSwitch({ lang, section }: { lang: CourseCode; section: string }) {
  const ref = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const close = (e: Event) => {
      const el = ref.current;
      if (!el?.open) return;
      if (e instanceof KeyboardEvent ? e.key === "Escape" : !el.contains(e.target as Node)) el.open = false;
    };
    document.addEventListener("click", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("click", close);
      document.removeEventListener("keydown", close);
    };
  }, []);
  const keep = SHARED_SECTIONS.find((s) => under(section, s));
  return (
    <details className="course-switch" ref={ref} data-course={lang}>
      <summary aria-label={`Course: ${COURSES[lang].name}. Change course`}>
        <span lang={lang}>{COURSES[lang].native}</span>
        <span aria-hidden="true">▾</span>
      </summary>
      <ul>
        {COURSE_CODES.map((code) => (
          <li key={code}>
            <a
              href={coursePath(code, keep ?? "/")}
              aria-current={code === lang ? "true" : undefined}
              data-course={code}
            >
              <span lang={code}>{COURSES[code].native}</span> <small>{COURSES[code].name}</small>
            </a>
          </li>
        ))}
      </ul>
    </details>
  );
}

export default function NavLinks() {
  const lang = useNavCourse();
  const section = sectionOf(usePathname());
  return (
    <>
      <CourseSwitch lang={lang} section={section} />
      <nav className="tabbar" aria-label="Sections">
        {TABS.map((t) => (
          <a
            key={t.section}
            href={coursePath(lang, t.section)}
            aria-current={isCurrent(section, t) ? "page" : undefined}
          >
            <Icon name={t.icon} />
            <span>{t.label}</span>
          </a>
        ))}
      </nav>
    </>
  );
}

/** Second-level links inside "Me": two belong to the course, two are shared. */
export function MeLinks() {
  const lang = useNavCourse();
  const section = sectionOf(usePathname());
  const links = [
    { href: coursePath(lang, "/progress"), section: "/progress", label: "Progress" },
    { href: coursePath(lang, "/onboarding"), section: "/onboarding", label: "Where to start" },
    { href: "/account/", section: "/account", label: "Account" },
    { href: "/privacy/", section: "/privacy", label: "Privacy" },
  ];
  return (
    <nav className="sublinks" aria-label="Me">
      {links.map((l) => (
        <a key={l.label} href={l.href} aria-current={under(section, l.section) ? "page" : undefined}>
          {l.label}
        </a>
      ))}
    </nav>
  );
}
