import { Features } from "@/components/landing/features";
import { FinalCta, HowItWorks, Security, Technology } from "@/components/landing/sections";
import { Hero } from "@/components/landing/hero";
import { Problems } from "@/components/landing/problems";

export default function LandingPage() {
  return (
    <>
      <Hero />
      <Problems />
      <Features />
      <HowItWorks />
      <Technology />
      <Security />
      <FinalCta />
    </>
  );
}
