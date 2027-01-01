"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import type { z } from "zod";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/form";
import { api, ApiError, errorMessage, workspacePreference } from "@/services/api";
import type { Me } from "@/types/api";
import { AuthShell, FormError } from "./auth-shell";
import { PasswordInput } from "./password-input";
import { registerSchema } from "./schemas";
import { useRedirectIfSignedIn } from "./session";

export function RegisterForm() {
  const router = useRouter();
  const client = useQueryClient();
  useRedirectIfSignedIn("/dashboard");
  const form = useForm<z.infer<typeof registerSchema>>({
    resolver: zodResolver(registerSchema),
    defaultValues: { full_name: "", email: "", password: "" },
  });
  const register = useMutation({
    mutationFn: (body: z.infer<typeof registerSchema>) =>
      api<Me>("/auth/register", { method: "POST", body }),
    onSuccess: (me) => {
      workspacePreference.clear();
      client.clear();
      client.setQueryData(["me"], me);
      router.replace("/dashboard");
    },
  });
  const { errors } = form.formState;
  const server = register.error instanceof ApiError ? register.error.fields : {};
  return (
    <AuthShell
      title="Create your account"
      description="You get a workspace of your own, ready for your first project."
      footer={
        <>
          Already have an account?{" "}
          <Link href="/login" className="text-accent-text font-medium underline">
            Sign In
          </Link>
        </>
      }
    >
      <form
        method="post"
        noValidate
        className="space-y-5"
        onSubmit={form.handleSubmit((v) => register.mutate(v))}
      >
        <FormError>{register.error && errorMessage(register.error)}</FormError>
        <Field label="Your name" error={errors.full_name?.message ?? server.full_name}>
          <Input autoComplete="name" {...form.register("full_name")} />
        </Field>
        <Field label="Email address" error={errors.email?.message ?? server.email}>
          <Input type="email" autoComplete="username" {...form.register("email")} />
        </Field>
        <Field
          label="Password"
          hint="At least 10 characters, with letters and a number or symbol."
          error={errors.password?.message ?? server.password}
        >
          <PasswordInput autoComplete="new-password" {...form.register("password")} />
        </Field>
        <Button
          type="submit"
          size="lg"
          className="w-full"
          disabled={register.isPending || register.isSuccess}
        >
          {register.isPending ? "Creating account…" : "Create Account"}
        </Button>
      </form>
    </AuthShell>
  );
}
