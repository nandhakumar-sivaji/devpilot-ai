import type { Metadata } from "next";
import { ResetPasswordForm } from "@/features/auth/recovery-forms";

export const metadata: Metadata = { title: "Choose a New Password" };

export default function ResetPasswordPage() {
  return <ResetPasswordForm />;
}
