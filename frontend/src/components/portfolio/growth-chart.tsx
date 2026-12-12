"use client";

import { ChevronDownIcon } from "lucide-react";
import { useMemo, useState } from "react";

import { TimeSeriesChart, type SeriesPoint } from "@/components/charts/time-series-chart";
import { Panel, Segmented } from "@/components/panel";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { date, inr, inrCompact, pct, tone } from "@/lib/format";
import { usePortfolioGrowth } from "@/lib/queries";
import type { Scope } from "@/lib/types";
import { cn } from "@/lib/utils";

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const shift = (months: number, days = 0) => {
  const d = new Date();
  d.setMonth(d.getMonth() - months);
  d.setDate(d.getDate() - days);
  return iso(d);
};
const fyStart = (back: number) => {
  const d = new Date();
  return new Date((d.getMonth() >= 3 ? d.getFullYear() : d.getFullYear() - 1) - back, 3, 1);
};

const RANGES: { value: string; label: string; menu?: string; span: () => [string, string] }[] = [
  { value: "1m", label: "1M", span: () => [shift(1), ""] },
  { value: "6m", label: "6M", span: () => [shift(6), ""] },
  { value: "1y", label: "1Y", span: () => [shift(12), ""] },
  { value: "3y", label: "3Y", span: () => [shift(36), ""] },
  { value: "all", label: "All", span: () => ["1990-01-01", ""] },
  { value: "1w", label: "1W", menu: "Last week", span: () => [shift(0, 7), ""] },
  { value: "3m", label: "3M", menu: "Last 3 months", span: () => [shift(3), ""] },
  { value: "ytd", label: "YTD", menu: "This calendar year", span: () => [`${new Date().getFullYear()}-01-01`, ""] },
  { value: "fy", label: "This FY", menu: "This financial year", span: () => [iso(fyStart(0)), ""] },
  { value: "lfy", label: "Last FY", menu: "Last financial year", span: () => [iso(fyStart(1)), `${fyStart(0).getFullYear()}-03-31`] },
  { value: "2y", label: "2Y", menu: "Last 2 years", span: () => [shift(24), ""] },
  { value: "5y", label: "5Y", menu: "Last 5 years", span: () => [shift(60), ""] },
];
const BUTTONS = RANGES.filter((r) => !r.menu);
const MENU = RANGES.filter((r) => r.menu);

export function GrowthChart({ scope }: { scope: Scope }) {
  const [range, setRange] = useState("all");
  const [custom, setCustom] = useState<[string, string]>(() => [shift(12), iso(new Date())]);
  const [hover, setHover] = useState<string | null>(null);
  const preset = RANGES.find((r) => r.value === range);
  const [start, end] = preset ? preset.span() : custom;
  const { data, isPending, isError } = usePortfolioGrowth(start, end, scope);
  const extra = range === "custom" ? "Custom" : preset?.menu ? preset.label : null;

  const { value, invested, byDate } = useMemo(() => {
    const series = data?.series ?? [];
    return {
      value: series.map((p) => ({ time: p.date, value: p.value })),
      invested: series.map((p) => ({ time: p.date, value: p.invested })),
      byDate: new Map(series.map((p) => [p.date, p])),
    };
  }, [data]);

  const shown = (hover && byDate.get(hover)) || data?.series[data.series.length - 1];
  const gain = shown ? shown.value - shown.invested : null;

  return (
    <Panel
      className="h-full"
      title="Your money over time"
      actions={
        <div className="flex items-center gap-1.5">
          <Segmented label="Time range" options={BUTTONS} value={range} onChange={setRange} />
          <DropdownMenu>
            <DropdownMenuTrigger
              className={cn(
                "flex min-h-8 items-center gap-1 rounded border border-border px-2 text-xs text-muted-foreground hover:text-foreground",
                extra && "bg-surface font-medium text-foreground",
              )}
            >
              {extra ?? "More"} <ChevronDownIcon className="size-3.5" />
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              {MENU.map((r) => (
                <DropdownMenuItem key={r.value} onClick={() => setRange(r.value)}>{r.menu}</DropdownMenuItem>
              ))}
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={() => setRange("custom")}>Custom dates…</DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      }
      bodyClassName="p-0"
    >
      {range === "custom" && (
        <div className="flex flex-wrap items-center gap-2 border-b border-border px-4 py-2 text-xs text-muted-foreground">
          <label className="flex items-center gap-1.5">From
            <Input type="date" className="h-7 w-auto" value={custom[0]} max={custom[1]}
              onChange={(e) => e.target.value && setCustom([e.target.value, custom[1]])} />
          </label>
          <label className="flex items-center gap-1.5">To
            <Input type="date" className="h-7 w-auto" value={custom[1]} min={custom[0]} max={iso(new Date())}
              onChange={(e) => e.target.value && setCustom([custom[0], e.target.value])} />
          </label>
        </div>
      )}
      <div className="num flex flex-wrap items-baseline gap-x-4 gap-y-1 px-4 pt-3">
        <span className="text-xl font-medium">{shown ? inr(shown.value) : "–"}</span>
        <span className="text-sm text-muted-foreground">{shown ? `${inr(shown.invested)} invested` : ""}</span>
        <span className={cn("text-sm", tone(gain))}>
          {shown && gain !== null && `${inr(gain, { signed: true })} (${pct(shown.invested ? (gain / shown.invested) * 100 : null, { signed: true })})`}
        </span>
        <span className="text-xs text-muted-foreground">{shown ? date(shown.date) : ""}</span>
      </div>
      <div className="px-1 pb-1">
        {isPending ? (
          <Skeleton className="m-3 h-[248px]" />
        ) : isError || value.length < 2 ? (
          <p className="grid h-[260px] place-items-center px-6 text-center text-sm text-muted-foreground">
            {isError ? "Couldn't load your history." : "Add dated buys to see how your money grew."}
          </p>
        ) : (
          <TimeSeriesChart data={value} secondary={invested} height={260} onHover={(p: SeriesPoint | null) => setHover(p?.time ?? null)} />
        )}
      </div>
      <p className="border-t border-border px-4 py-2 text-[11px] text-muted-foreground">
        Shaded: what your holdings were worth each day. Dashed: what you had put in.
        {data && data.excluded_count > 0 &&
          ` ${data.excluded_count} holding${data.excluded_count > 1 ? "s" : ""} without purchase dates (${inrCompact(data.excluded_invested)} invested) left out; add dates on their pages to include them.`}
      </p>
    </Panel>
  );
}
