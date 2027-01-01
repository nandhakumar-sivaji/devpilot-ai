import type { Metadata, Viewport } from "next";
import { Doto, Montserrat } from "next/font/google";
import { Providers } from "@/components/shared/providers";
import "@/styles/globals.css";

const montserrat = Montserrat({ variable: "--font-montserrat", subsets: ["latin"] });
const doto = Doto({ variable: "--font-doto", subsets: ["latin"], weight: "900" });

export const metadata: Metadata = {
  title: {
    default: "DevPilot AI: From Requirements to Code. From Code to Deployment.",
    template: "%s | DevPilot AI",
  },
  description:
    "An AI software engineering workspace for requirements, architecture, code review, testing, bug investigation and DevOps.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: dark)", color: "#080808" },
    { media: "(prefers-color-scheme: light)", color: "#fbf9f6" },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${montserrat.variable} ${doto.variable}`} suppressHydrationWarning>
      <body className="min-h-dvh antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
