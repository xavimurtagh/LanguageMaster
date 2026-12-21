"use client";

import { usePathname } from "next/navigation";
import Icon, { type IconName } from "./Icon";

// Five sections, always labelled (recognition over recall). On phones this is a
// bottom tab bar in the thumb zone; on wider screens it sits in the top bar.
const TABS: { href: string; label: string; icon: IconName; also: string[] }[] = [
  { href: "/", label: "Learn", icon: "learn", also: ["/learn", "/read"] },
  { href: "/review", label: "Review", icon: "review", also: [] },
  { href: "/speak", label: "Speak", icon: "speak", also: [] },
  { href: "/talk", label: "Talk", icon: "talk", also: [] },
  { href: "/progress", label: "Me", icon: "me", also: ["/account", "/onboarding", "/login", "/privacy"] },
];

function under(path: string, href: string): boolean {
  return path === href || path.startsWith(`${href}/`);
}

function isCurrent(rawPath: string, tab: (typeof TABS)[number]): boolean {
  const path = rawPath.replace(/\/$/, "") || "/";
  if (tab.href === "/" ? path === "/" : under(path, tab.href)) return true;
  return tab.also.some((h) => under(path, h));
}

export default function NavLinks() {
  const path = usePathname();
  return (
    <nav className="tabbar" aria-label="Sections">
      {TABS.map((t) => (
        <a key={t.href} href={t.href} aria-current={isCurrent(path, t) ? "page" : undefined}>
          <Icon name={t.icon} />
          <span>{t.label}</span>
        </a>
      ))}
    </nav>
  );
}

// Second-level links inside "Me".
const ME_LINKS = [
  { href: "/progress", label: "Progress" },
  { href: "/account", label: "Account" },
  { href: "/onboarding", label: "Placement" },
  { href: "/privacy", label: "Privacy" },
];

export function MeLinks() {
  const path = usePathname().replace(/\/$/, "") || "/";
  return (
    <nav className="sublinks" aria-label="Me">
      {ME_LINKS.map((l) => (
        <a key={l.href} href={l.href} aria-current={under(path, l.href) ? "page" : undefined}>
          {l.label}
        </a>
      ))}
    </nav>
  );
}
