"use client";

import { Menu } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Logo } from "@/components/shared/logo";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";

const links = [
  { href: "/#product", label: "Product" },
  { href: "/#features", label: "Features" },
  { href: "/#how-it-works", label: "How it works" },
  { href: "/#technology", label: "Technology" },
  { href: "/docs", label: "Documentation" },
];

export function SiteHeader() {
  const [open, setOpen] = useState(false);
  return (
    <header className="bg-background/95 sticky top-0 z-40 border-b">
      <div className="container-page flex h-18 items-center justify-between gap-6">
        <Link href="/" aria-label="DevPilot AI home" className="flex rounded-lg">
          <Logo />
        </Link>
        <nav
          aria-label="Main"
          className="hidden items-center gap-5 text-sm font-medium whitespace-nowrap lg:flex xl:gap-7"
        >
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="hover:text-accent-text transition-colors"
            >
              {link.label}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-2">
          <ThemeToggle />
          <Button asChild variant="ghost" className="hidden sm:inline-flex">
            <Link href="/login">Sign In</Link>
          </Button>
          <Button asChild className="hidden sm:inline-flex">
            <Link href="/register">Get Started</Link>
          </Button>
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button variant="ghost" size="icon" aria-label="Open menu" className="lg:hidden">
                <Menu />
              </Button>
            </DialogTrigger>
            <DialogContent title="Menu" side="left">
              <nav aria-label="Mobile" className="flex flex-col gap-1">
                {links.map((link) => (
                  <Link
                    key={link.href}
                    href={link.href}
                    onClick={() => setOpen(false)}
                    className="hover:bg-muted -mx-3 rounded-lg px-3 py-2.5 font-medium"
                  >
                    {link.label}
                  </Link>
                ))}
                <Button asChild variant="outline" className="mt-5">
                  <Link href="/login">Sign In</Link>
                </Button>
                <Button asChild className="mt-1">
                  <Link href="/register">Get Started</Link>
                </Button>
              </nav>
            </DialogContent>
          </Dialog>
        </div>
      </div>
    </header>
  );
}
