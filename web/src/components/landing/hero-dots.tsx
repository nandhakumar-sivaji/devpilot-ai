"use client";

import { useTheme } from "next-themes";
import dynamic from "next/dynamic";
import { useSyncExternalStore } from "react";

const DotGrid = dynamic(() => import("@/components/react-bits/DotGrid"), { ssr: false });

const query = "(min-width: 1024px) and (pointer: fine) and (prefers-reduced-motion: no-preference)";
const subscribe = (notify: () => void) => {
  const media = window.matchMedia(query);
  media.addEventListener("change", notify);
  return () => media.removeEventListener("change", notify);
};

/** Dots that react to the pointer. Phones and people who prefer less motion never download it. */
export function HeroDots() {
  const enabled = useSyncExternalStore(
    subscribe,
    () => window.matchMedia(query).matches,
    () => false,
  );
  const { resolvedTheme } = useTheme();
  if (!enabled) return null;
  const light = resolvedTheme === "light";
  return (
    <div aria-hidden="true" className="absolute inset-0 -z-10">
      <DotGrid
        shape="square"
        dotSize={3}
        gap={21}
        baseColor={light ? "#d9d1c8" : "#2b2626"}
        activeColor={light ? "#c41022" : "#ff5a68"}
        proximity={130}
        glow={0}
        shockStrength={3}
        fade={0.35}
        dpr={1}
      />
    </div>
  );
}
