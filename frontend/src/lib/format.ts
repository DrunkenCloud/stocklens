
const inrFull = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const inrPrecise = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 2, maximumFractionDigits: 2 });
const plain = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });

export const DASH = "–";

export function inr(v: number | null | undefined, opts: { precise?: boolean; signed?: boolean } = {}): string {
  if (v === null || v === undefined || Number.isNaN(v)) return DASH;
  const s = (opts.precise ? inrPrecise : inrFull).format(Math.abs(v));
  if (opts.signed) return `${v > 0 ? "+" : v < 0 ? "−" : ""}${s}`;
  return v < 0 ? `−${s}` : s;
}

export function inrCompact(v: number | null | undefined): string {
  if (v === null || v === undefined) return DASH;
  const a = Math.abs(v);
  const sign = v < 0 ? "−" : "";
  if (a >= 1e7) return `${sign}₹${(a / 1e7).toLocaleString("en-IN", { maximumFractionDigits: a >= 1e9 ? 0 : 2, minimumFractionDigits: a >= 1e9 ? 0 : 2 })} Cr`;
  if (a >= 1e5) return `${sign}₹${(a / 1e5).toFixed(2)} L`;
  return `${sign}${inrFull.format(a)}`;
}

export function pct(v: number | null | undefined, opts: { signed?: boolean; digits?: number } = {}): string {
  if (v === null || v === undefined || Number.isNaN(v)) return DASH;
  const s = `${Math.abs(v).toFixed(opts.digits ?? 2)}%`;
  if (opts.signed) return `${v > 0 ? "+" : v < 0 ? "−" : ""}${s}`;
  return v < 0 ? `−${s}` : s;
}

export function num(v: number | null | undefined, digits = 2): string {
  if (v === null || v === undefined) return DASH;
  return v.toLocaleString("en-IN", { maximumFractionDigits: digits });
}

export function qty(v: number): string {
  return plain.format(v);
}

export function tone(v: number | null | undefined): string {
  if (!v) return "text-muted-foreground";
  return v > 0 ? "text-gain" : "text-loss";
}

export function date(iso: string | null | undefined): string {
  if (!iso) return DASH;
  return new Date(iso.length === 10 ? `${iso}T00:00:00` : iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

export function time(iso: string | null | undefined): string {
  if (!iso) return DASH;
  return new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
}

export function ago(iso: string | null | undefined): string {
  if (!iso) return DASH;
  const mins = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins} min ago`;
  const hrs = Math.round(mins / 60);
  if (hrs < 24) return `${hrs} h ago`;
  return time(iso);
}

const BROKER_COLORS: Record<string, string> = {
  ICICI: "var(--broker-icici)",
  Zerodha: "var(--broker-zerodha)",
  Groww: "var(--broker-groww)",
};

export const CHART_COLORS = ["#387ed1", "#e8a33d", "#5367ff", "#0a9b6e", "#c2549d", "#7a8b99", "#d0743c", "#2aa3b5", "#8f6ed5", "#b5a642", "#4f9d69", "#d4568a", "#8a6d3b", "#3fa7a0", "#9c7fd6", "#a0a0a0"];

export const ASSET_CLASS: Record<string, { label: string; color: string }> = {
  equity: { label: "Equity", color: "#387ed1" },
  debt: { label: "Debt", color: "#0a9b6e" },
  cash: { label: "Cash", color: "#7fb7a4" },
  hybrid: { label: "Hybrid", color: "#8f6ed5" },
  gold: { label: "Gold", color: "#d9a520" },
  silver: { label: "Silver", color: "#9aa3ad" },
  other: { label: "Other", color: "#a0a0a0" },
};

export const MARKET_CAP: Record<string, { label: string; color: string }> = {
  large: { label: "Large cap", color: "#387ed1" },
  mid: { label: "Mid cap", color: "#e8a33d" },
  small: { label: "Small cap", color: "#c2549d" },
  overseas: { label: "Overseas", color: "#2aa3b5" },
  unranked: { label: "Not ranked", color: "#7a8b99" },
  unpublished: { label: "Holdings not published", color: "#c8c8c8" },
};

export function brokerColor(broker: string): string {
  return BROKER_COLORS[broker] ?? "var(--broker-other)";
}
