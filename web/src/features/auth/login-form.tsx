"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import type { z } from "zod";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/form";
import { safeNext } from "@/lib/utils";
import { api, errorMessage } from "@/services/api";
import type { Me } from "@/types/api";
import { AuthShell, FormError } from "./auth-shell";
import { PasswordInput } from "./password-input";
import { loginSchema } from "./schemas";
import { useRedirectIfSignedIn } from "./session";

export function LoginForm() {
  const router = useRouter();
  const client = useQueryClient();
  const target = safeNext(useSearchParams().get("next"));
  useRedirectIfSignedIn(target);
  const form = useForm<z.infer<typeof loginSchema>>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "", remember: false },
  });
  const login = useMutation({
    mutationFn: (body: z.infer<typeof loginSchema>) =>
      api<Me>("/auth/login", { method: "POST", body }),
    onSuccess: (me) => {
      client.clear();
      client.setQueryData(["me"], me);
      router.replace(target);
    },
  });
  const { errors } = form.formState;
  return (
    <AuthShell
      title="Welcome Back to DevPilot AI"
      description="Sign in to continue your software engineering workspace."
      footer={
        <>
          New here?{" "}
          <Link href="/register" className="text-accent-text font-medium underline">
            Create Account
          </Link>
        </>
      }
    >
      <form
        method="post"
        noValidate
        className="space-y-5"
        onSubmit={form.handleSubmit((v) => login.mutate(v))}
      >
        <FormError>{login.error && errorMessage(login.error)}</FormError>
        <Field label="Email address" error={errors.email?.message}>
          <Input type="email" autoComplete="username" {...form.register("email")} />
        </Field>
        <Field
          label="Password"
          error={errors.password?.message}
          action={
            <Link
              href="/forgot-password"
              className="text-accent-text text-sm font-medium underline"
            >
              Forgot password?
            </Link>
          }
        >
          <PasswordInput autoComplete="current-password" {...form.register("password")} />
        </Field>
        <label className="flex w-fit items-center gap-2.5 text-sm">
          <input type="checkbox" className="accent-primary size-4" {...form.register("remember")} />
          Remember me for 30 days
        </label>
        <Button
          type="submit"
          size="lg"
          className="w-full"
          disabled={login.isPending || login.isSuccess}
        >
          {login.isPending || login.isSuccess ? "Signing in…" : "Sign In"}
        </Button>
      </form>
    </AuthShell>
  );
}
