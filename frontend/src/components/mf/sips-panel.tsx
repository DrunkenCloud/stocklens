"use client";

import { PencilIcon, PlusIcon } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { SipForm, type SipFormTarget } from "@/components/mf/sip-form";
import { Panel } from "@/components/panel";
import { Button } from "@/components/ui/button";
import { brokerColor, date, inr } from "@/lib/format";
import type { Sip } from "@/lib/types";

const ordinal = (n: number) => `${n}${[11, 12, 13].includes(n % 100) ? "th" : ["th", "st", "nd", "rd"][n % 10] ?? "th"}`;

export function SipsPanel({ sips, fund }: { sips: Sip[]; fund?: { code: number; label: string } }) {
  const [form, setForm] = useState<{ open: boolean; target: SipFormTarget }>({ open: false, target: {} });
  const monthly = sips.filter((s) => s.next_due).reduce((t, s) => t + s.amount, 0);

  return (
    <Panel
      title={<>SIPs {monthly > 0 && <span className="num font-normal text-muted-foreground">({inr(monthly)} a month)</span>}</>}
      actions={<Button size="sm" variant="outline" onClick={() => setForm({ open: true, target: { fund } })}><PlusIcon /> Add SIP</Button>}
      bodyClassName="p-0"
    >
      {sips.length === 0 ? (
        <p className="p-6 text-center text-sm text-muted-foreground">No SIPs. Add one and its monthly purchases are entered for you.</p>
      ) : (
        <ul className="num divide-y divide-border/70 text-[13px]">
          {sips.map((s) => (
            <li key={s.id} className="flex items-center gap-3 px-4 py-2.5">
              <span className="size-2 shrink-0 rounded-full" style={{ background: brokerColor(s.broker) }} title={s.broker} />
              <div className="min-w-0 flex-1">
                {fund ? (
                  <div className="font-medium">{inr(s.amount)} on the {ordinal(s.day)} at {s.broker}</div>
                ) : (
                  <Link href={`/fund/?code=${s.code}`} className="block truncate font-medium hover:text-accent-blue">{s.label}</Link>
                )}
                <div className="text-xs text-muted-foreground">
                  {!fund && `${inr(s.amount)} on the ${ordinal(s.day)} at ${s.broker} · `}
                  {s.instalments} instalment{s.instalments === 1 ? "" : "s"}, {inr(s.invested)} since {date(s.start_date)}
                  {" · "}
                  {s.next_due ? `next ${date(s.next_due)}` : `ended${s.end_date ? ` ${date(s.end_date)}` : ""}`}
                </div>
              </div>
              <button type="button" onClick={() => setForm({ open: true, target: { sip: s } })} aria-label="Edit SIP"
                className="shrink-0 rounded p-1.5 text-text-tertiary hover:bg-muted hover:text-foreground">
                <PencilIcon className="size-3.5" />
              </button>
            </li>
          ))}
        </ul>
      )}
      <SipForm open={form.open} onOpenChange={(open) => setForm((f) => ({ ...f, open }))} target={form.target} />
    </Panel>
  );
}
