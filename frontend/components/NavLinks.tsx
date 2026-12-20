"use client";

import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Learn" },
  { href: "/talk", label: "Talk" },
  { href: "/read", label: "Read" },
  { href: "/speak", label: "Speak" },
  { href: "/review", label: "Review" },
  { href: "/progress", label: "Progress" },
  { href: "/onboarding", label: "Placement" },
  { href: "/account", label: "Account" },
];

function isCurrent(path: string, href: string): boolean {
  const p = path.replace(/\/$/, "") || "/";
  if (href === "/") return p === "/" || p.startsWith("/learn");
  return p === href || p.startsWith(`${href}/`);
}

export default function NavLinks() {
  const path = usePathname();
  return (
    <nav className="nav-links" aria-label="Sections">
      {LINKS.map((l) => (
        <a key={l.href} href={l.href} aria-current={isCurrent(path, l.href) ? "page" : undefined}>
          {l.label}
        </a>
      ))}
    </nav>
  );
}
