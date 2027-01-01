import Link from "next/link";
import { Logo } from "@/components/shared/logo";
import { ThemeToggle } from "@/components/shared/theme-toggle";

export function AuthShell({
  title,
  description,
  children,
  footer,
}: {
  title: string;
  description: string;
  children: React.ReactNode;
  footer?: React.ReactNode;
}) {
  return (
    <div className="relative isolate grid min-h-dvh lg:grid-cols-2">
      <div className="flex flex-col px-5 py-6 sm:px-10">
        <div className="flex items-center justify-between">
          <Link href="/" aria-label="DevPilot AI home" className="rounded-lg">
            <Logo />
          </Link>
          <ThemeToggle />
        </div>
        <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center py-12">
          <h1 className="text-page">{title}</h1>
          <p className="text-muted-foreground mt-3">{description}</p>
          <div className="mt-8">{children}</div>
          {footer && <div className="text-muted-foreground mt-8 text-sm">{footer}</div>}
        </main>
      </div>
      <div aria-hidden="true" className="bg-card relative hidden overflow-hidden border-l lg:block">
        <div className="bg-band absolute inset-0 [clip-path:polygon(12%_0,58%_0,100%_52%,100%_100%,86%_100%)]" />
        <p className="text-section absolute bottom-12 left-12 max-w-[11ch]">
          From requirements to code.
        </p>
      </div>
    </div>
  );
}

export function FormError({ children }: { children?: React.ReactNode }) {
  return children ? (
    <p
      role="alert"
      className="border-destructive text-destructive rounded-lg border px-4 py-3 text-sm"
    >
      {children}
    </p>
  ) : null;
}

export function OutboxNote({ delivery }: { delivery: "email" | "local_outbox" }) {
  if (delivery === "email") return <>Check your inbox.</>;
  return (
    <>
      Email is in local mode, so nothing was sent. Open the newest file in the{" "}
      <code>.local/outbox</code> folder of the project to get the link.
    </>
  );
}
