"use client";

import { XIcon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { BROKERS, FundPicker } from "@/components/mf/mf-form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { useDeleteSip, useSaveSip } from "@/lib/queries";
import type { Sip } from "@/lib/types";
import { cn } from "@/lib/utils";

export interface SipFormTarget {
  fund?: { code: number; label: string };
  sip?: Sip;
}

const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

export function SipForm({ open, onOpenChange, target }: { open: boolean; onOpenChange: (o: boolean) => void; target: SipFormTarget }) {
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-full overflow-y-auto sm:max-w-md">
        {open && <FormBody key={target.sip?.id ?? target.fund?.code ?? "new"} target={target} onDone={() => onOpenChange(false)} />}
      </SheetContent>
    </Sheet>
  );
}

function FormBody({ target, onDone }: { target: SipFormTarget; onDone: () => void }) {
  const sip = target.sip;
  const [fund, setFund] = useState(sip ? { code: sip.code, label: sip.label } : target.fund ?? null);
  const initialBroker = sip?.broker ?? "ICICI";
  const [broker, setBroker] = useState(BROKERS.includes(initialBroker) ? initialBroker : "Other");
  const [otherBroker, setOtherBroker] = useState(BROKERS.includes(initialBroker) ? "" : initialBroker);
  const [amount, setAmount] = useState(sip ? String(sip.amount) : "");
  const [start, setStart] = useState(sip?.start_date ?? today());
  const [day, setDay] = useState(sip ? String(sip.day) : String(Number(today().slice(8))));
  const [end, setEnd] = useState(sip?.end_date ?? "");
  const [error, setError] = useState<string | null>(null);
  const save = useSaveSip();
  const remove = useDeleteSip();

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const brokerName = broker === "Other" ? otherBroker.trim() : broker;
    if (!fund) return setError("Choose the fund first.");
    if (!(Number(amount) > 0)) return setError("Enter the monthly amount.");
    if (!(Number(day) >= 1 && Number(day) <= 31)) return setError("SIP day is 1 to 31.");
    if (!start) return setError("Enter the start date.");
    if (end && end < start) return setError("End date is before the start date.");
    if (!brokerName) return setError("Enter where you hold it.");
    setError(null);
    save.mutate(
      { id: sip?.id, input: { code: fund.code, broker: brokerName, amount: Number(amount), day: Number(day), start_date: start, end_date: end || null } },
      {
        onSuccess: () => {
          toast.success(sip ? "SIP updated" : "SIP added; past instalments are being filled in");
          onDone();
        },
        onError: (err) => setError(err.message),
      },
    );
  };

  return (
    <form onSubmit={submit} className="flex min-h-full flex-col">
      <SheetHeader>
        <SheetTitle>{sip ? "Edit SIP" : "Add SIP"}</SheetTitle>
        <SheetDescription>
          Every month on the SIP day, a purchase is added at that day&apos;s NAV (the next business day&apos;s if markets are shut),
          once the NAV is out. Instalments since the start date are filled in; ones you already entered are matched, not repeated.
        </SheetDescription>
      </SheetHeader>
      <div className="flex-1 space-y-5 px-4">
        <div className="space-y-2">
          <Label>Fund</Label>
          {fund ? (
            <div className="flex items-center justify-between gap-2 rounded-md border border-input bg-surface px-3 py-2">
              <div className="min-w-0 truncate font-medium">{fund.label}</div>
              {!sip && !target.fund && (
                <button type="button" onClick={() => setFund(null)} className="rounded p-1 text-muted-foreground hover:text-foreground" aria-label="Choose a different fund">
                  <XIcon className="size-4" />
                </button>
              )}
            </div>
          ) : (
            <div className="rounded-md border border-input bg-surface">
              <FundPicker onPick={(s) => setFund({ code: s.code, label: s.plan ? `${s.name} (${s.plan})` : s.name })} />
            </div>
          )}
        </div>

        <fieldset className="space-y-2">
          <legend className="text-sm font-medium">Held at</legend>
          <div className="flex gap-1.5">
            {[...BROKERS, "Other"].map((b) => (
              <button key={b} type="button" aria-pressed={broker === b} onClick={() => setBroker(b)}
                className={cn("flex-1 rounded-md border border-input px-2 py-1.5 text-sm", broker === b && "border-foreground bg-foreground text-background")}>
                {b}
              </button>
            ))}
          </div>
          {broker === "Other" && <Input aria-label="Where you hold it" value={otherBroker} onChange={(e) => setOtherBroker(e.target.value)} placeholder="e.g. Kuvera, AMC direct" />}
        </fieldset>

        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-2">
            <Label htmlFor="sip-amount">Monthly amount (₹)</Label>
            <Input id="sip-amount" inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} />
          </div>
          <div className="space-y-2">
            <Label htmlFor="sip-day">SIP day of month</Label>
            <Input id="sip-day" inputMode="numeric" value={day} onChange={(e) => setDay(e.target.value)} />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-2">
            <Label htmlFor="sip-start">Start date</Label>
            <Input id="sip-start" type="date" value={start}
              onChange={(e) => { setStart(e.target.value); if (!sip && e.target.value) setDay(String(Number(e.target.value.slice(8)))); }} />
          </div>
          <div className="space-y-2">
            <Label htmlFor="sip-end">End date <span className="font-normal text-muted-foreground">(optional)</span></Label>
            <Input id="sip-end" type="date" value={end} min={start} onChange={(e) => setEnd(e.target.value)} />
          </div>
        </div>
        {sip && <p className="text-xs text-muted-foreground">To stop a SIP, set the end date. Changing the amount applies to instalments not added yet.</p>}
        {error && <p role="alert" className="text-sm text-loss">{error}</p>}
      </div>
      <SheetFooter className="flex-row gap-2">
        {sip && (
          <Button type="button" variant="outline" className="text-loss" disabled={remove.isPending}
            onClick={() => remove.mutate(sip.id, { onSuccess: () => { toast.success("SIP removed; its purchases stay"); onDone(); }, onError: (e) => setError(e.message) })}>
            Remove
          </Button>
        )}
        <Button type="submit" disabled={save.isPending} className="flex-1">
          {save.isPending ? "Saving…" : sip ? "Save changes" : "Add SIP"}
        </Button>
      </SheetFooter>
    </form>
  );
}
