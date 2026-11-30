import { useState } from "react";
import { rupees } from "./api";
import { Card, Icon, Pill, type Tone } from "./ui";

// End-of-day summary (PS 02 bonus): voice/summary.py classifies what the rep said and words the day for the
// rep (spoken), the shop owner (WhatsApp) and the manager (brief). Totals on screen come from the DMS, not Gemini.
type Said = { i: number; rep: string; text: string; label: string };
type ShopMsg = { order_id: string; message: string; shop: string; owner: string; total: number };
type Summary = {
  date: string; language: string; said: Said[]; labels: Record<string, number>;
  totals: { orders_placed: number; value_placed: number; awaiting_approval: number; approved: number; rejected: number };
  rep_recap: string; manager_brief: string[]; shop_messages: ShopMsg[]; unverified_numbers: number[];
};

const LABEL: Record<string, { text: string; tone: Tone }> = {
  order_item: { text: "Order items", tone: "brand" }, correction: { text: "Corrections", tone: "neutral" },
  confirmation: { text: "Confirmations", tone: "ok" }, complaint: { text: "Complaints", tone: "bad" },
  stock_request: { text: "Stock asks", tone: "warn" }, competitor_info: { text: "Competitor info", tone: "accent" },
  payment: { text: "Payment", tone: "neutral" }, other: { text: "Other", tone: "neutral" },
};
const SIGNALS = ["complaint", "stock_request", "competitor_info"];

function speak(text: string) {
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "en-IN"; // recap is Hinglish / Tanglish in Latin script; an Indian English voice reads it best
  speechSynthesis.speak(u);
}

export function DaySummary({ query, audience }: { query: string; audience: "rep" | "manager" }) {
  const [s, setS] = useState<Summary | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [copied, setCopied] = useState<string | null>(null);
  const load = async () => {
    setBusy(true); setErr(null);
    try {
      const r = await fetch(`/api/summary?${query}`);
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail ?? "failed");
      setS(d);
      if (audience === "rep" && d.rep_recap) speak(d.rep_recap);
    } catch (e) { setErr(String((e as Error).message)); } finally { setBusy(false); }
  };
  const copy = (m: ShopMsg) => navigator.clipboard?.writeText(m.message).then(() => { setCopied(m.order_id); setTimeout(() => setCopied(null), 1500); });
  const signals = s?.said.filter((x) => SIGNALS.includes(x.label)) ?? [];

  return (
    <Card className="flex flex-col gap-4 p-4">
      <div className="flex items-center gap-3">
        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-accent-soft text-accent"><Icon name="languages" /></span>
        <div className="min-w-0 flex-1">
          <h2 className="font-bold">{audience === "rep" ? "Day summary" : "Team brief"}</h2>
          <p className="text-xs text-muted">{audience === "rep" ? "Spoken recap for you, WhatsApp note for each shop" : "What your reps did and heard in the market today"}</p>
        </div>
        <button onClick={load} disabled={busy}
          className="flex min-h-10 items-center gap-2 rounded-xl bg-brand px-3 text-sm font-bold text-white transition hover:bg-brand-dark disabled:opacity-60">
          <Icon name={busy ? "clock" : "zap"} size={16} />{busy ? "Writing…" : s ? "Refresh" : "Make it"}
        </button>
      </div>
      {err && <p role="alert" className="text-sm font-semibold text-bad">{err}</p>}
      {s && (
        <>
          <div className="grid grid-cols-3 gap-2 rounded-xl bg-canvas p-3 text-center">
            <Fig label="Placed" value={String(s.totals.orders_placed)} />
            <Fig label="Value" value={rupees(s.totals.value_placed)} />
            <Fig label="Waiting / rejected" value={`${s.totals.awaiting_approval} / ${s.totals.rejected}`} />
          </div>
          {Object.keys(s.labels).length > 0 && (
            <div>
              <p className="mb-1.5 text-xs font-semibold text-muted">What was said, sorted ({s.said.length} lines)</p>
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(s.labels).map(([k, n]) => <Pill key={k} tone={LABEL[k]?.tone ?? "neutral"}>{LABEL[k]?.text ?? k} · {n}</Pill>)}
              </div>
            </div>
          )}
          {s.unverified_numbers.length > 0 && (
            <Pill tone="warn" icon="alert">Check figures: {s.unverified_numbers.join(", ")} not in today's records</Pill>
          )}

          {audience === "rep" && s.rep_recap && (
            <div className="rounded-xl border border-line p-3">
              <div className="mb-1 flex items-center justify-between">
                <p className="text-xs font-semibold text-muted">For you</p>
                <button onClick={() => speak(s.rep_recap)} className="flex min-h-9 items-center gap-1 rounded-lg px-2 text-sm font-semibold text-brand hover:bg-brand-soft">
                  <Icon name="volume" size={16} />Listen
                </button>
              </div>
              <p className="text-sm leading-relaxed">{s.rep_recap}</p>
            </div>
          )}

          {audience === "rep" && s.shop_messages.map((m) => (
            <div key={m.order_id} className="rounded-xl border border-line p-3">
              <p className="mb-1 text-xs font-semibold text-muted">For {m.owner} · {m.shop} · {rupees(m.total)}</p>
              <p className="whitespace-pre-line text-sm leading-relaxed">{m.message}</p>
              <div className="mt-2 flex gap-2">
                <a href={`https://wa.me/?text=${encodeURIComponent(m.message)}`} target="_blank" rel="noreferrer"
                  className="flex min-h-9 items-center gap-1 rounded-lg bg-emerald-600 px-3 text-sm font-bold text-white hover:bg-emerald-700">
                  <Icon name="send" size={15} />WhatsApp
                </a>
                <button onClick={() => copy(m)} className="min-h-9 rounded-lg border border-line px-3 text-sm font-semibold">{copied === m.order_id ? "Copied" : "Copy"}</button>
              </div>
            </div>
          ))}

          {audience === "manager" && s.manager_brief.length > 0 && (
            <ul className="flex list-disc flex-col gap-1.5 pl-5 text-sm leading-relaxed">
              {s.manager_brief.map((b, i) => <li key={i}>{b}</li>)}
            </ul>
          )}
          {audience === "manager" && signals.length > 0 && (
            <div>
              <p className="mb-1.5 text-xs font-semibold text-muted">Market signals, in the rep's words</p>
              <ul className="flex flex-col gap-1.5">
                {signals.map((x) => (
                  <li key={x.i} className="flex items-start gap-2 text-sm">
                    <Pill tone={LABEL[x.label].tone}>{LABEL[x.label].text}</Pill>
                    <span className="italic text-ink-2">“{x.text}” <span className="not-italic text-muted">· {x.rep}</span></span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </Card>
  );
}

function Fig({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="tabular text-base font-extrabold">{value}</p>
      <p className="text-[11px] font-medium text-muted">{label}</p>
    </div>
  );
}
