"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { createContext, use, useCallback, useEffect, useMemo, useState } from "react";
import { Loader } from "@/components/shared/loader";
import { ErrorState } from "@/components/shared/states";
import { api, ApiError, hasSessionHint, workspacePreference } from "@/services/api";
import type { Me, Membership, Role } from "@/types/api";

const roles: Role[] = ["viewer", "member", "admin", "owner"];

type Session = {
  me: Me;
  workspace: Membership;
  can: (role: Role) => boolean;
  switchWorkspace: (id: string) => void;
};

const SessionContext = createContext<Session | null>(null);

export function useSession(): Session {
  const session = use(SessionContext);
  if (!session) throw new Error("useSession needs SessionProvider");
  return session;
}

export function useMe(enabled = true) {
  return useQuery({
    queryKey: ["me"],
    queryFn: () => api<Me>("/auth/me"),
    enabled,
    staleTime: 60_000,
  });
}

/** Sends people who are already signed in from the login page to the dashboard. */
export function useRedirectIfSignedIn(target: string) {
  const router = useRouter();
  const [hint, setHint] = useState(false);
  // The cookie is only readable in the browser, so this waits until the page has loaded.
  useEffect(() => setHint(hasSessionHint()), []); // eslint-disable-line react-hooks/set-state-in-effect
  const { data } = useMe(hint);
  useEffect(() => {
    if (data) router.replace(target);
  }, [data, router, target]);
}

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const client = useQueryClient();
  const { data: me, error, refetch } = useMe();
  const [selected, setSelected] = useState(() => workspacePreference.get());
  const signedOut = error instanceof ApiError && error.status === 401;

  useEffect(() => {
    if (signedOut) router.replace(`/login?next=${encodeURIComponent(window.location.pathname)}`);
  }, [signedOut, router]);

  const workspace = me?.organizations.find((o) => o.id === selected) ?? me?.organizations[0];
  // Requests read the preference, so it must name a workspace the user still belongs to.
  if (workspace && workspacePreference.get() !== workspace.id)
    workspacePreference.set(workspace.id);

  const switchWorkspace = useCallback(
    (id: string) => {
      workspacePreference.set(id);
      setSelected(id);
      client.removeQueries({ predicate: (query) => query.queryKey[0] !== "me" });
      router.push("/dashboard");
    },
    [client, router],
  );

  const value = useMemo<Session | null>(
    () =>
      me && workspace
        ? {
            me,
            workspace,
            switchWorkspace,
            can: (role) => roles.indexOf(workspace.role) >= roles.indexOf(role),
          }
        : null,
    [me, workspace, switchWorkspace],
  );

  if (value) return <SessionContext value={value}>{children}</SessionContext>;
  if (error && !signedOut) {
    return (
      <main className="container-page py-16">
        <ErrorState error={error} onRetry={() => void refetch()} />
      </main>
    );
  }
  if (me && !workspace) {
    return (
      <main className="container-page py-16">
        <p>You are not a member of any workspace. Ask an admin to add you.</p>
      </main>
    );
  }
  return (
    <main className="flex min-h-dvh items-center justify-center">
      <Loader label="Loading your workspace" />
    </main>
  );
}

export function useLogout() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api("/auth/logout", { method: "POST" }),
    onSuccess: () => {
      workspacePreference.clear();
      client.clear();
      // A full load, so nothing from the session stays in memory.
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign("/login");
    },
  });
}
