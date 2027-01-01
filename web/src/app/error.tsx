"use client";

import { Button } from "@/components/ui/button";

export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return (
    <main className="container-page flex min-h-dvh flex-col items-start justify-center gap-5">
      <h1 className="text-section">Something went wrong</h1>
      <p className="text-muted-foreground">
        This page failed to load. Trying again often fixes it.
      </p>
      <Button onClick={reset}>Try again</Button>
    </main>
  );
}
