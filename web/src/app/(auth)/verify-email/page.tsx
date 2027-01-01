import type { Metadata } from "next";
import { VerifyEmail } from "@/features/auth/recovery-forms";

export const metadata: Metadata = { title: "Confirm Email" };

export default function VerifyEmailPage() {
  return <VerifyEmail />;
}
