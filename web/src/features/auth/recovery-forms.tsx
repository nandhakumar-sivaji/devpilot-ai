"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import type { z } from "zod";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/form";
import { api, errorMessage } from "@/services/api";
import type { EmailMessage } from "@/types/api";
import { AuthShell, FormError, OutboxNote } from "./auth-shell";
import { PasswordInput } from "./password-input";
import { forgotSchema, resetSchema } from "./schemas";

const backToLogin = (
  <Link href="/login" className="text-accent-text font-medium underline">
    Back to Sign In
  </Link>
);

export function ForgotPasswordForm() {
  const form = useForm<z.infer<typeof forgotSchema>>({
    resolver: zodResolver(forgotSchema),
    defaultValues: { email: "" },
  });
  const request = useMutation({
    mutationFn: (body: z.infer<typeof forgotSchema>) =>
      api<EmailMessage>("/auth/forgot-password", { method: "POST", body }),
  });
  return (
    <AuthShell
      title="Reset your password"
      description="Enter your email address to get a reset link. It works for one hour."
      footer={backToLogin}
    >
      {request.data ? (
        <p role="status" className="rounded-lg border p-4 leading-relaxed">
          {request.data.message} <OutboxNote delivery={request.data.delivery} />
        </p>
      ) : (
        <form
          method="post"
          noValidate
          className="space-y-5"
          onSubmit={form.handleSubmit((v) => request.mutate(v))}
        >
          <FormError>{request.error && errorMessage(request.error)}</FormError>
          <Field label="Email address" error={form.formState.errors.email?.message}>
            <Input type="email" autoComplete="username" {...form.register("email")} />
          </Field>
          <Button type="submit" size="lg" className="w-full" disabled={request.isPending}>
            {request.isPending ? "Requesting…" : "Get Reset Link"}
          </Button>
        </form>
      )}
    </AuthShell>
  );
}

/** Reads the token from the address once, then removes it from the address bar and history. */
function useFragmentToken(): string | null {
  const [token, setToken] = useState<string | null>(null);
  const read = useRef(false);
  useEffect(() => {
    if (read.current) return;
    read.current = true;
    setToken(new URLSearchParams(window.location.hash.slice(1)).get("token") ?? "");
    window.history.replaceState(null, "", window.location.pathname);
  }, []);
  return token;
}

export function ResetPasswordForm() {
  const token = useFragmentToken();
  const form = useForm<z.infer<typeof resetSchema>>({
    resolver: zodResolver(resetSchema),
    defaultValues: { password: "", confirm: "" },
  });
  const reset = useMutation({
    mutationFn: ({ password }: { password: string }) =>
      api<{ message: string }>("/auth/reset-password", {
        method: "POST",
        body: { token, password },
      }),
  });
  const { errors } = form.formState;
  return (
    <AuthShell
      title="Choose a new password"
      description="This signs you out on every device."
      footer={backToLogin}
    >
      {reset.data ? (
        <p role="status" className="rounded-lg border p-4">
          {reset.data.message}
        </p>
      ) : token === "" ? (
        <FormError>
          This page needs a reset link.{" "}
          <Link href="/forgot-password" className="underline">
            Ask for one
          </Link>
          .
        </FormError>
      ) : (
        <form
          method="post"
          noValidate
          className="space-y-5"
          onSubmit={form.handleSubmit((v) => reset.mutate(v))}
        >
          <FormError>{reset.error && errorMessage(reset.error)}</FormError>
          <Field
            label="New password"
            hint="At least 10 characters, with letters and a number or symbol."
            error={errors.password?.message}
          >
            <PasswordInput autoComplete="new-password" {...form.register("password")} />
          </Field>
          <Field label="New password again" error={errors.confirm?.message}>
            <PasswordInput autoComplete="new-password" {...form.register("confirm")} />
          </Field>
          <Button type="submit" size="lg" className="w-full" disabled={!token || reset.isPending}>
            {reset.isPending ? "Saving…" : "Save New Password"}
          </Button>
        </form>
      )}
    </AuthShell>
  );
}

export function VerifyEmail() {
  const token = useFragmentToken();
  // A button rather than an automatic request, because mail scanners open links on their own.
  const verify = useMutation({
    mutationFn: () =>
      api<{ message: string }>("/auth/verify-email", { method: "POST", body: { token } }),
  });
  return (
    <AuthShell
      title="Confirm your email"
      description="This proves that the address on your account is yours."
      footer={
        <Link href="/dashboard" className="text-accent-text font-medium underline">
          Go to the dashboard
        </Link>
      }
    >
      <div className="space-y-5">
        <FormError>
          {verify.error
            ? errorMessage(verify.error)
            : token === "" && "This page needs a confirmation link."}
        </FormError>
        {verify.data ? (
          <p role="status" className="rounded-lg border p-4">
            {verify.data.message}
          </p>
        ) : (
          <Button
            size="lg"
            className="w-full"
            disabled={!token || verify.isPending}
            onClick={() => verify.mutate()}
          >
            {verify.isPending ? "Confirming…" : "Confirm Email"}
          </Button>
        )}
      </div>
    </AuthShell>
  );
}
