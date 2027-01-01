import ShinyText from "@/components/react-bits/ShinyText";

/** The brand loader: a row of square dots that light up in turn, with a label. */
export function Loader({ label }: { label: string }) {
  return (
    <div role="status" className="flex flex-col items-center gap-4 py-16">
      <span aria-hidden="true" className="flex gap-1.5">
        {[0, 1, 2, 3, 4].map((i) => (
          <span
            key={i}
            className="loader-dot bg-primary size-2.5"
            style={{ animationDelay: `${i * 120}ms` }}
          />
        ))}
      </span>
      <ShinyText
        text={label}
        color="var(--muted-foreground)"
        shineColor="var(--foreground)"
        speed={2}
        className="text-sm font-medium"
      />
    </div>
  );
}
