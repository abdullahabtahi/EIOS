import Link from "next/link";
import { REPO_URL } from "./assets";

const LINKS = [
  { href: "#demo", label: "Demo" },
  { href: "#system", label: "The system" },
  { href: "#capabilities", label: "Capabilities" },
  { href: "#geo", label: "Geospatial" },
  { href: "#product", label: "Product" },
  { href: "#architecture", label: "Architecture" },
  { href: "#results", label: "Results" },
] as const;

export function SiteNav() {
  return (
    <header className="fde-nav">
      <Link href="/" className="fde-wordmark" aria-label="EIOS home">
        EIOS
      </Link>
      <nav aria-label="Case study sections" className="fde-nav-links">
        {LINKS.map((l) => (
          <a key={l.href} href={l.href}>
            {l.label}
          </a>
        ))}
      </nav>
      <a href={REPO_URL} className="fde-nav-cta">
        View the code <span aria-hidden="true">→</span>
      </a>
    </header>
  );
}
