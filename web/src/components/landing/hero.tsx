import Image from "next/image";
import Link from "next/link";
import BlurText from "@/components/react-bits/BlurText";
import { Button } from "@/components/ui/button";
import { HeroDots } from "./hero-dots";
import previewDark from "../../../public/dashboard-dark.png";
import previewLight from "../../../public/dashboard-light.png";

const alt =
  "The DevPilot AI dashboard with quick actions, project counts and recent activity from the demo workspace";

export function Hero() {
  return (
    <section className="relative isolate">
      <div
        aria-hidden="true"
        className="bg-band absolute inset-y-0 right-0 -z-10 hidden w-[46%] [clip-path:polygon(18%_0,56%_0,100%_62%,100%_100%,84%_100%)] lg:block"
      />
      <HeroDots />
      <div className="container-page pt-14 pb-20 lg:pt-20">
        <h1 className="text-display max-w-[17ch]">
          <BlurText
            text="Build Better Software. Develop Smarter with"
            trigger="load"
            direction="bottom"
            delay={70}
            stepDuration={0.35}
            blur={8}
            distance={24}
            className="!contents"
          />{" "}
          <span className="hero-accent decoration-primary font-sans font-bold tracking-tight underline decoration-[0.07em] underline-offset-[0.14em]">
            AI.
          </span>
        </h1>
        <p className="mt-8 max-w-[38rem] text-lg leading-relaxed">
          DevPilot AI is an intelligent software engineering platform that brings AI-powered
          requirements analysis, architecture planning, code reviews, automated testing, bug
          investigation, and DevOps assistance into one unified workspace.
        </p>
        <div className="mt-9 flex flex-wrap gap-3">
          <Button asChild size="lg">
            <Link href="/register">Get Started</Link>
          </Button>
          <Button asChild size="lg" variant="outline" className="bg-background">
            <Link href="/#features">Explore Features</Link>
          </Button>
        </div>
        <div className="bg-card mt-16 overflow-hidden rounded-xl border shadow-2xl">
          <Image
            src={previewDark}
            alt={alt}
            priority
            sizes="(min-width: 1216px) 1136px, 92vw"
            className="hidden w-full dark:block"
          />
          <Image
            src={previewLight}
            alt={alt}
            sizes="(min-width: 1216px) 1136px, 92vw"
            className="w-full dark:hidden"
          />
        </div>
      </div>
    </section>
  );
}
