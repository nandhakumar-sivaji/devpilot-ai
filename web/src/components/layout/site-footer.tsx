import Link from "next/link";
import { Logo } from "@/components/shared/logo";
import { site } from "@/lib/site";

const links = [
  { href: "/#product", label: "About DevPilot AI" },
  { href: "/#features", label: "Features" },
  { href: "/#security", label: "Security" },
  { href: "/docs", label: "Documentation" },
];

export function SiteFooter() {
  return (
    <footer className="border-t">
      <div className="container-page flex flex-col gap-8 py-12 md:flex-row md:justify-between">
        <div className="space-y-3">
          <Logo />
          <p className="text-muted-foreground text-sm">{site.tagline}</p>
        </div>
        <nav
          aria-label="Footer"
          className="flex flex-wrap items-start gap-x-8 gap-y-3 text-sm font-medium"
        >
          {links.map((link) => (
            <Link key={link.href} href={link.href} className="hover:text-accent-text">
              {link.label}
            </Link>
          ))}
          <a href={site.github} target="_blank" rel="noreferrer" className="hover:text-accent-text">
            GitHub
          </a>
        </nav>
      </div>
      <div className="container-page">
        <div className="text-muted-foreground flex flex-wrap justify-between gap-2 border-t py-6 text-sm">
          <p>© 2026 DevPilot AI</p>
          <p>Contact details will be added here.</p>
        </div>
      </div>
    </footer>
  );
}
