"use client";

import { LogoLoop } from "@/components/react-bits/LogoLoop";

type Technology = readonly [name: string, role: string];

function Item({ item: [name, role] }: { item: Technology }) {
  return (
    <span className="block whitespace-nowrap">
      <span className="font-dot block text-4xl leading-tight font-black">{name}</span>
      <span className="text-muted-foreground block text-sm">{role}</span>
    </span>
  );
}

export function TechLoop({ items }: { items: Technology[] }) {
  return (
    <>
      <div className="motion-reduce:hidden">
        <LogoLoop
          logos={items.map((item) => ({ node: <Item item={item} />, title: item[0] }))}
          speed={45}
          gap={64}
          logoHeight={72}
          pauseOnHover
          intro={false}
          ariaLabel="Technologies in DevPilot AI"
        />
      </div>
      <ul className="container-page hidden flex-wrap gap-x-12 gap-y-8 motion-reduce:flex">
        {items.map((item) => (
          <li key={item[0]}>
            <Item item={item} />
          </li>
        ))}
      </ul>
    </>
  );
}
