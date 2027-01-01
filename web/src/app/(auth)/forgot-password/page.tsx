import type { Metadata } from "next";
import { ForgotPasswordForm } from "@/features/auth/recovery-forms";

export const metadata: Metadata = { title: "Reset Password" };

export default function ForgotPasswordPage() {
  return <ForgotPasswordForm />;
}
