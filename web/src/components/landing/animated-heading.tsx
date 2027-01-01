import BlurText from "@/components/react-bits/BlurText";
import { cn } from "@/lib/utils";

/** A section heading whose words come into focus one after another when it scrolls into view. */
export function AnimatedHeading({ text, className }: { text: string; className?: string }) {
  return (
    <h2 className={cn("text-section", className)}>
      <BlurText
        text={text}
        direction="bottom"
        delay={70}
        stepDuration={0.3}
        blur={6}
        distance={18}
      />
    </h2>
  );
}
