"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

/** A thin bar at the top that starts when a link is clicked and finishes when the page changes. */
export function RouteProgress() {
  const path = usePathname();
  const bar = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const element = bar.current;
    if (element?.dataset.state === "loading") element.dataset.state = "done";
  }, [path]);

  useEffect(() => {
    const onClick = (event: MouseEvent) => {
      if (event.defaultPrevented && !(event.target instanceof Element)) return;
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)
        return;
      const link = event.target instanceof Element ? event.target.closest("a") : null;
      if (!link || link.target || link.origin !== window.location.origin) return;
      if (link.pathname === window.location.pathname) return;
      if (bar.current) bar.current.dataset.state = "loading";
    };
    document.addEventListener("click", onClick, true);
    return () => document.removeEventListener("click", onClick, true);
  }, []);

  return <div ref={bar} aria-hidden="true" data-state="idle" className="route-progress" />;
}
