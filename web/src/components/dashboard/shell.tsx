"use client";

import { Check, ChevronsUpDown, CircleHelp, LogOut, Menu, Settings } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import { Logo } from "@/components/shared/logo";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { Badge } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import {
  Dropdown,
  DropdownContent,
  DropdownItem,
  DropdownLabel,
  DropdownSeparator,
  DropdownTrigger,
} from "@/components/ui/dropdown";
import { useLogout, useSession } from "@/features/auth/session";
import { navigation } from "@/lib/navigation";
import { cn } from "@/lib/utils";
import { errorMessage } from "@/services/api";
import { GlobalSearch } from "./global-search";
import { Notifications } from "./notifications";
import { VerifyBanner } from "./verify-banner";

function SideNav({ onNavigate }: { onNavigate?: () => void }) {
  const path = usePathname();
  return (
    <nav aria-label="Dashboard" className="space-y-6">
      {navigation.map((group, index) => (
        <div key={group.heading ?? index}>
          {group.heading && (
            <p className="text-muted-foreground mb-2 px-3 text-xs font-medium">{group.heading}</p>
          )}
          <ul className="space-y-0.5">
            {group.items.map(({ href, label, icon: Icon }) => {
              const active = href === "/dashboard" ? path === href : path.startsWith(href);
              return (
                <li key={href}>
                  <Link
                    href={href}
                    onClick={onNavigate}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                      active
                        ? "bg-muted"
                        : "text-muted-foreground hover:bg-muted hover:text-foreground",
                    )}
                  >
                    <Icon
                      className={cn("size-4", active && "text-accent-text")}
                      aria-hidden="true"
                    />
                    {label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}

function WorkspaceSwitcher() {
  const { me, workspace, switchWorkspace } = useSession();
  return (
    <Dropdown>
      <DropdownTrigger asChild>
        <Button
          variant="ghost"
          className="min-w-0 shrink px-2"
          aria-label={`Workspace: ${workspace.name}`}
        >
          <span className="truncate">{workspace.name}</span>
          {workspace.is_demo && <Badge className="max-sm:hidden">Demo</Badge>}
          <ChevronsUpDown className="text-muted-foreground" />
        </Button>
      </DropdownTrigger>
      <DropdownContent align="start">
        <DropdownLabel>Workspaces</DropdownLabel>
        {me.organizations.map((o) => (
          <DropdownItem key={o.id} onSelect={() => switchWorkspace(o.id)}>
            <span className="flex-1 truncate">{o.name}</span>
            {o.id === workspace.id && <Check aria-label="Current" />}
          </DropdownItem>
        ))}
        <DropdownSeparator />
        <DropdownItem asChild>
          <Link href="/dashboard/settings#workspaces">Create or manage workspaces</Link>
        </DropdownItem>
      </DropdownContent>
    </Dropdown>
  );
}

function ProfileMenu() {
  const { me, workspace } = useSession();
  const logout = useLogout();
  const initials = me.user.full_name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
  return (
    <Dropdown>
      <DropdownTrigger asChild>
        <button
          aria-label="Your account"
          className="bg-muted flex size-9 items-center justify-center rounded-full text-xs font-semibold"
        >
          {initials}
        </button>
      </DropdownTrigger>
      <DropdownContent>
        <div className="px-2.5 py-2">
          <p className="font-medium">{me.user.full_name}</p>
          <p className="text-muted-foreground text-xs break-all">{me.user.email}</p>
          <p className="text-muted-foreground mt-1 text-xs capitalize">
            {workspace.role} of this workspace
          </p>
        </div>
        <DropdownSeparator />
        <DropdownItem asChild>
          <Link href="/dashboard/settings">
            <Settings /> Settings
          </Link>
        </DropdownItem>
        <DropdownItem
          onSelect={() =>
            logout.mutate(undefined, { onError: (error) => toast.error(errorMessage(error)) })
          }
        >
          <LogOut /> Sign Out
        </DropdownItem>
      </DropdownContent>
    </Dropdown>
  );
}

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);
  return (
    <div className="lg:grid lg:grid-cols-[15.5rem_1fr]">
      <aside className="sticky top-0 hidden h-dvh overflow-y-auto border-r px-3 py-5 lg:block">
        <Link
          href="/dashboard"
          aria-label="Dashboard overview"
          className="mb-7 block rounded-lg px-2"
        >
          <Logo />
        </Link>
        <SideNav />
      </aside>
      <div className="min-w-0">
        <header className="bg-background sticky top-0 z-30 flex h-16 items-center gap-1.5 border-b px-3 sm:px-6">
          <Dialog open={menuOpen} onOpenChange={setMenuOpen}>
            <DialogTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Open navigation"
                className="lg:hidden"
              >
                <Menu />
              </Button>
            </DialogTrigger>
            <DialogContent title="DevPilot AI" side="left">
              <SideNav onNavigate={() => setMenuOpen(false)} />
            </DialogContent>
          </Dialog>
          <WorkspaceSwitcher />
          <div className="ml-auto flex items-center gap-1">
            <GlobalSearch />
            <Notifications />
            <Button asChild variant="ghost" size="icon" className="max-sm:hidden">
              <Link href="/docs" aria-label="Help">
                <CircleHelp />
              </Link>
            </Button>
            <ThemeToggle />
            <ProfileMenu />
          </div>
        </header>
        <VerifyBanner />
        <main key={path} className="page-enter mx-auto w-full max-w-6xl px-4 py-8 sm:px-6">
          {children}
        </main>
      </div>
    </div>
  );
}

export function PageHeader({
  title,
  description,
  children,
}: {
  title: string;
  description?: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        <h1 className="text-page break-words">{title}</h1>
        {description && <p className="text-muted-foreground mt-1.5 max-w-2xl">{description}</p>}
      </div>
      {children && <div className="flex flex-wrap gap-2">{children}</div>}
    </div>
  );
}
