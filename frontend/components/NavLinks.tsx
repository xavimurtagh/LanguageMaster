"use client";

import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Talk" },
  { href: "/read", label: "Read" },
  { href: "/speak", label: "Speak" },
  { href: "/review", label: "Review" },
  { href: "/progress", label: "Progress" },
  { href: "/onboarding", label: "Placement" },
  { href: "/account", label: "Account" },
];

export default function NavLinks() {
  const path = usePathname();
  return (
    <nav className="nav-links" aria-label="Sections">
      {LINKS.map((l) => (
        <a key={l.href} href={l.href} aria-current={path === l.href ? "page" : undefined}>
          {l.label}
        </a>
      ))}
    </nav>
  );
}
