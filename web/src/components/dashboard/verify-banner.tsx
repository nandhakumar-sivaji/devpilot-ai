"use client";

import { useMutation } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { OutboxNote } from "@/features/auth/auth-shell";
import { useSession } from "@/features/auth/session";
import { api, errorMessage } from "@/services/api";
import type { EmailMessage } from "@/types/api";

export function VerifyBanner() {
  const { me } = useSession();
  const resend = useMutation({
    mutationFn: () => api<EmailMessage>("/auth/resend-verification", { method: "POST" }),
  });
  if (me.user.email_verified_at) return null;
  return (
    <div
      role="status"
      className="bg-muted flex flex-wrap items-center gap-x-4 gap-y-2 border-b px-4 py-2.5 text-sm sm:px-6"
    >
      {resend.data ? (
        <p>
          {resend.data.message} <OutboxNote delivery={resend.data.delivery} />
        </p>
      ) : (
        <>
          <p>
            {resend.error ? errorMessage(resend.error) : "Your email address is not confirmed yet."}
          </p>
          <Button variant="link" disabled={resend.isPending} onClick={() => resend.mutate()}>
            Get a new confirmation link
          </Button>
        </>
      )}
    </div>
  );
}
