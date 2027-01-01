"use client";

import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/form";
import { useDebounced } from "@/hooks/use-debounced";
import { api, errorMessage } from "@/services/api";
import type { SearchHit } from "@/types/api";

export function GlobalSearch() {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const query = useDebounced(text.trim());
  const ready = query.length >= 2;
  const { data, error, isFetching } = useQuery({
    queryKey: ["search", query],
    queryFn: ({ signal }) => api<SearchHit[]>(`/search?q=${encodeURIComponent(query)}`, { signal }),
    enabled: open && ready,
  });

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setOpen(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (!next) setText("");
      }}
    >
      <DialogTrigger asChild>
        <Button
          variant="ghost"
          aria-label="Search"
          className="md:border-border text-muted-foreground px-3 md:w-52 md:justify-start md:border"
        >
          <Search />
          <span className="hidden flex-1 text-left font-normal md:inline">Search</span>
          <kbd className="hidden font-sans text-xs font-normal md:inline">Ctrl K</kbd>
        </Button>
      </DialogTrigger>
      <DialogContent title="Search this workspace" className="top-24 translate-y-0">
        <Input
          type="search"
          aria-label="Search text"
          placeholder="Project, repository or result"
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <div aria-live="polite" className="mt-4 text-sm">
          {!ready && <p className="text-muted-foreground">Type at least two characters.</p>}
          {error && <p className="text-destructive">{errorMessage(error)}</p>}
          {ready && isFetching && !data && <p className="text-muted-foreground">Searching…</p>}
          {data?.length === 0 && (
            <p className="text-muted-foreground">Nothing matches “{query}”.</p>
          )}
          {data && data.length > 0 && (
            <ul className="-mx-2">
              {data.map((hit) => (
                <li key={`${hit.kind}-${hit.id}`}>
                  <Link
                    href={hit.link}
                    onClick={() => setOpen(false)}
                    className="hover:bg-muted flex items-center justify-between gap-3 rounded-lg px-2 py-2.5"
                  >
                    <span className="truncate font-medium">{hit.title}</span>
                    <Badge>{hit.kind}</Badge>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
