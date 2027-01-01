"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";
import { PageHeader } from "@/components/dashboard/shell";
import { ConfirmDialog } from "@/components/shared/confirm-dialog";
import { ErrorState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, Skeleton } from "@/components/ui/card";
import { Field, Input, Select } from "@/components/ui/form";
import { PasswordInput } from "@/features/auth/password-input";
import { newPassword } from "@/features/auth/schemas";
import { useSession } from "@/features/auth/session";
import { api, errorMessage } from "@/services/api";
import { UsageCard } from "./usage-card";
import type { Member, Membership, Role } from "@/types/api";

const onError = (error: unknown) => toast.error(errorMessage(error));
const nameSchema = z.object({
  name: z.string().trim().min(1, "Enter a name.").max(120, "Use 120 characters or fewer."),
});

function NameForm({
  label,
  initial,
  submit,
  onSubmit,
  resetAfter,
}: {
  label: string;
  initial: string;
  submit: string;
  onSubmit: (name: string) => Promise<unknown>;
  resetAfter?: boolean;
}) {
  const form = useForm({ resolver: zodResolver(nameSchema), defaultValues: { name: initial } });
  const save = useMutation({
    mutationFn: (v: { name: string }) => onSubmit(v.name),
    onSuccess: () => resetAfter && form.reset(),
    onError,
  });
  return (
    <form
      method="post"
      noValidate
      className="flex flex-wrap items-start gap-3"
      onSubmit={form.handleSubmit((v) => save.mutate(v))}
    >
      <Field label={label} error={form.formState.errors.name?.message} className="min-w-56 flex-1">
        <Input {...form.register("name")} />
      </Field>
      <Button type="submit" variant="outline" className="mt-7 h-11" disabled={save.isPending}>
        {submit}
      </Button>
    </form>
  );
}

const passwordSchema = z.object({
  current_password: z.string().min(1, "Enter your current password."),
  new_password: newPassword,
});

function PasswordForm() {
  const form = useForm<z.infer<typeof passwordSchema>>({
    resolver: zodResolver(passwordSchema),
    defaultValues: { current_password: "", new_password: "" },
  });
  const save = useMutation({
    mutationFn: (body: z.infer<typeof passwordSchema>) =>
      api<{ message: string }>("/users/me/password", { method: "POST", body }),
    onSuccess: ({ message }) => {
      toast.success(message);
      form.reset();
    },
    onError,
  });
  const { errors } = form.formState;
  return (
    <form
      method="post"
      noValidate
      className="space-y-5"
      onSubmit={form.handleSubmit((v) => save.mutate(v))}
    >
      <Field label="Current password" error={errors.current_password?.message}>
        <PasswordInput autoComplete="current-password" {...form.register("current_password")} />
      </Field>
      <Field
        label="New password"
        hint="At least 10 characters, with letters and a number or symbol."
        error={errors.new_password?.message}
      >
        <PasswordInput autoComplete="new-password" {...form.register("new_password")} />
      </Field>
      <Button type="submit" variant="outline" disabled={save.isPending}>
        Change Password
      </Button>
    </form>
  );
}

function Members() {
  const { me, workspace, can } = useSession();
  const client = useQueryClient();
  const base = `/organizations/${workspace.id}/members`;
  const { data, error, refetch } = useQuery({
    queryKey: ["members", workspace.id],
    queryFn: () => api<Member[]>(base),
  });
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<Role>("member");
  const refresh = () => client.invalidateQueries({ queryKey: ["members"] });
  const add = useMutation({
    mutationFn: () => api<Member>(base, { method: "POST", body: { email, role } }),
    onSuccess: (member) => {
      toast.success(`${member.full_name} was added`);
      setEmail("");
      void refresh();
    },
    onError,
  });
  const change = useMutation({
    mutationFn: (v: { id: string; role: Role }) =>
      api(`${base}/${v.id}`, { method: "PATCH", body: { role: v.role } }),
    onSuccess: (_, v) => {
      toast.success("Role changed");
      void refresh();
      if (v.id === me.user.id) void client.invalidateQueries({ queryKey: ["me"] });
    },
    onError,
  });
  const options: Role[] = can("owner")
    ? ["viewer", "member", "admin", "owner"]
    : ["viewer", "member", "admin"];
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  return (
    <Card>
      <CardHeader title="Members" />
      {!data ? (
        <Skeleton className="m-5 h-24" />
      ) : (
        <ul className="divide-y">
          {data.map((m) => {
            const locked = !can("admin") || (m.role === "owner" && !can("owner"));
            return (
              <li key={m.user_id} className="flex flex-wrap items-center gap-3 px-5 py-3">
                <span className="min-w-0 flex-1 basis-56">
                  <span className="block truncate font-medium">
                    {m.full_name}
                    {m.user_id === me.user.id && " (you)"}
                  </span>
                  <span className="text-muted-foreground block truncate text-sm">{m.email}</span>
                </span>
                {locked ? (
                  <span className="text-sm capitalize">{m.role}</span>
                ) : (
                  <>
                    <Select
                      aria-label={`Role of ${m.full_name}`}
                      className="h-9 w-32 capitalize"
                      value={m.role}
                      disabled={change.isPending}
                      onChange={(e) =>
                        change.mutate({ id: m.user_id, role: e.target.value as Role })
                      }
                    >
                      {options.map((r) => (
                        <option key={r} value={r}>
                          {r}
                        </option>
                      ))}
                    </Select>
                    {m.user_id !== me.user.id && (
                      <ConfirmDialog
                        trigger={
                          <Button variant="ghost" size="sm">
                            Remove
                          </Button>
                        }
                        title={`Remove ${m.full_name}?`}
                        description="They lose access to this workspace right away. Their work stays."
                        confirm="Remove Member"
                        onConfirm={async () => {
                          await api(`${base}/${m.user_id}`, { method: "DELETE" });
                          void refresh();
                        }}
                      />
                    )}
                  </>
                )}
              </li>
            );
          })}
        </ul>
      )}
      {can("admin") && (
        <form
          method="post"
          className="flex flex-wrap items-end gap-3 border-t p-5"
          onSubmit={(e) => {
            e.preventDefault();
            add.mutate();
          }}
        >
          <Field label="Add a person by email" className="min-w-56 flex-1">
            <Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </Field>
          <Field label="Role" className="w-32">
            <Select
              className="capitalize"
              value={role}
              onChange={(e) => setRole(e.target.value as Role)}
            >
              {options.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </Select>
          </Field>
          <Button type="submit" variant="outline" className="h-11" disabled={add.isPending}>
            Add Member
          </Button>
          <p className="text-muted-foreground basis-full text-sm">
            The person needs a DevPilot AI account first.
          </p>
        </form>
      )}
    </Card>
  );
}

export function SettingsPage() {
  const { me, workspace, can, switchWorkspace } = useSession();
  const client = useQueryClient();
  const refreshMe = () => client.invalidateQueries({ queryKey: ["me"] });
  return (
    <>
      <PageHeader title="Settings" />
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Your profile" />
          <div className="space-y-5 p-5">
            <NameForm
              label="Name"
              initial={me.user.full_name}
              submit="Save"
              onSubmit={async (full_name) => {
                await api("/users/me", { method: "PATCH", body: { full_name } });
                await refreshMe();
                toast.success("Profile saved");
              }}
            />
            <p className="text-muted-foreground text-sm">Email: {me.user.email}</p>
          </div>
        </Card>
        <Card>
          <CardHeader title="Password" />
          <div className="p-5">
            <PasswordForm />
          </div>
        </Card>
        <div id="workspaces" className="space-y-6 lg:col-span-2">
          <Card>
            <CardHeader title="Workspaces" />
            <div className="space-y-6 p-5">
              {can("admin") && (
                <NameForm
                  key={workspace.id}
                  label="Name of this workspace"
                  initial={workspace.name}
                  submit="Rename"
                  onSubmit={async (name) => {
                    await api(`/organizations/${workspace.id}`, {
                      method: "PATCH",
                      body: { name },
                    });
                    await refreshMe();
                    toast.success("Workspace renamed");
                  }}
                />
              )}
              <NameForm
                label="New workspace"
                initial=""
                submit="Create"
                resetAfter
                onSubmit={async (name) => {
                  const created = await api<Membership>("/organizations", {
                    method: "POST",
                    body: { name },
                  });
                  await refreshMe();
                  toast.success("Workspace created");
                  switchWorkspace(created.id);
                }}
              />
            </div>
          </Card>
          <Members />
          <UsageCard />
          <p className="text-muted-foreground text-sm">Workspace id: {workspace.id}</p>
        </div>
      </div>
    </>
  );
}
