import { useEffect, useRef, useState } from "react";
import { rupees, usePoll } from "./api";
import { DecisionSheet, DecisionToast, InboxTab, useDecisions, type Decision } from "./RepInbox";
import { useSettings, VOICES, type Settings } from "./settings";
import { DaySummary } from "./Summary";
import { Card, Empty, Icon, LatencyBadge, Logo, Pill, STATUS_LABEL, STATUS_TONE, Switch, time, type IconName } from "./ui";
import { useVoiceSession, type OrderCard } from "./useVoiceSession";

type Shop = { retailer_id: string; name: string; area: string; outstanding: number; credit_limit: number;
  over_limit: boolean; overdue: boolean };
type Beat = { rep: string; shops: Shop[] };
type Order = { order_id: string; retailer_id: string; rep_id: string; status: string; total: number;
  created_at: string; placed_at: string | null; delivery_date: string | null; lines: { sku: string; boxes: number }[] };
type Tab = "today" | "orders" | "inbox" | "settings";

// the agent speaks units in full ("70 gram"); captions show the pack the way it is printed ("70g")
const UNITS: [RegExp, string][] = [[/kilo ?grams?|kilos?/gi, "kg"], [/milli ?lit(?:re|er)s?/gi, "ml"], [/grams?/gi, "g"], [/lit(?:re|er)s?/gi, "L"]];
const units =(t: string) => UNITS.reduce((s, [w, u]) => s.replace(new RegExp(String.raw`(\d)\s*(?:${w.source})\b`, "gi"), `$1${u}`), t);

const repId = () => new URLSearchParams(location.search).get("rep") ?? "rep2";
const TABS: { id: Tab; label: string; icon: IconName }[] = [
  { id: "today", label: "Today", icon: "store" },
  { id: "orders", label: "Orders", icon: "orders" },
  { id: "inbox", label: "Inbox", icon: "bell" },
  { id: "settings", label: "Settings", icon: "settings" },
];

const hashTab = (): Tab => (TABS.some((t) => `#${t.id}` === location.hash) ? location.hash.slice(1) as Tab : "today");

export default function Rep() {
  const [settings, update] = useSettings();
  const v = useVoiceSession(repId(), settings);
  const inbox = useDecisions(repId());
  const beat = usePoll<Beat>(`beats/${repId()}`, 15000);
  const orders = (usePoll<Order[]>("orders", 4000) ?? []).filter((o) => o.rep_id === repId() && o.lines.length > 0).reverse();
  const [tab, setTabState] = useState<Tab>(hashTab);
  const [session, setSession] = useState(false);
  const [open, setOpen] = useState<Decision | null>(null);

  // the tab lives in the URL hash, so the phone's back button steps through tabs and links can deep-link
  useEffect(() => {
    const sync = () => setTabState(hashTab());
    addEventListener("hashchange", sync);
    return () => removeEventListener("hashchange", sync);
  }, []);
  const setTab = (t: Tab) => { if (t !== tab) location.hash = t; };

  const start = (shop?: Shop) => { setSession(true); v.start(shop); };
  const close = () => { if (v.status !== "idle") v.stop(); v.clear(); setSession(false); };
  const openDecision = (d: Decision) => { setOpen(d); inbox.markSeen(d); };

  return (
    <div className="mx-auto flex h-dvh max-w-md flex-col bg-canvas">
      {inbox.toast && <DecisionToast d={inbox.toast} onOpen={() => openDecision(inbox.toast!)} onDismiss={inbox.dismiss} />}
      {open && <DecisionSheet d={open} onClose={() => setOpen(null)} />}

      {session ? <SessionScreen v={v} onClose={close} onAgain={() => { v.clear(); start(); }} /> : (
        <>
          <header className="flex items-center gap-3 px-5 pb-3 pt-5">
            <Logo size={40} />
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold uppercase tracking-wider text-muted">Aadesh AI</p>
              <h1 className="truncate text-xl font-extrabold">{tab === "today" ? `Namaste, ${beat?.rep ?? "…"}` : TABS.find((t) => t.id === tab)!.label}</h1>
            </div>
            <button onClick={() => setTab("inbox")} aria-label={`Inbox${inbox.unseen ? `, ${inbox.unseen} new` : ""}`}
              className="relative grid h-11 w-11 place-items-center rounded-full bg-white text-ink-2 shadow-[var(--shadow-card)]">
              <Icon name="bell" />
              {inbox.unseen > 0 && <span className="absolute -right-0.5 -top-0.5 grid h-5 min-w-5 place-items-center rounded-full bg-accent px-1 text-[11px] font-bold text-white">{inbox.unseen}</span>}
            </button>
          </header>

          <main className="flex-1 overflow-y-auto px-4 pb-6">
            {tab === "today" && <TodayTab beat={beat} orders={orders} onStart={start} />}
            {tab === "orders" && <OrdersTab orders={orders} beat={beat} />}
            {tab === "inbox" && <InboxTab inbox={inbox} onOpen={openDecision} />}
            {tab === "settings" && <SettingsTab s={settings} update={update} rep={beat?.rep} />}
          </main>

          <nav className="safe-bottom grid grid-cols-4 border-t border-line bg-white px-2 pt-2" aria-label="Main">
            {TABS.map((t) => (
              <button key={t.id} onClick={() => setTab(t.id)} aria-current={tab === t.id ? "page" : undefined}
                className={`relative flex min-h-14 flex-col items-center justify-center gap-1 rounded-xl text-xs font-semibold transition ${tab === t.id ? "text-brand" : "text-muted hover:text-ink-2"}`}>
                <Icon name={t.icon} size={22} stroke={tab === t.id ? 2.4 : 2} />
                {t.label}
                {t.id === "inbox" && inbox.unseen > 0 && <span className="absolute right-[28%] top-1.5 h-2 w-2 rounded-full bg-accent" />}
              </button>
            ))}
          </nav>
        </>
      )}
    </div>
  );
}

/* ---------------- Today ---------------- */

function TodayTab({ beat, orders, onStart }: { beat: Beat | null; orders: Order[]; onStart: (s?: Shop) => void }) {
  const today = new Date().toDateString();
  const placed = orders.filter((o) => o.status === "PLACED" && o.placed_at && new Date(o.placed_at).toDateString() === today);
  const flagged = beat?.shops.filter((s) => s.over_limit || s.overdue).length ?? 0;
  return (
    <div className="flex flex-col gap-4">
      <button onClick={() => onStart()} className="group relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand via-indigo-600 to-indigo-800 p-5 text-left text-white shadow-[var(--shadow-lift)] transition active:scale-[0.99]">
        <span className="pointer-events-none absolute -right-10 -top-10 h-40 w-40 rounded-full bg-white/10" aria-hidden="true" />
        <span className="pointer-events-none absolute -bottom-16 right-10 h-32 w-32 rounded-full bg-white/5" aria-hidden="true" />
        <span className="relative flex items-center gap-4">
          <span className="grid h-16 w-16 shrink-0 place-items-center rounded-full bg-white text-brand shadow-lg transition group-hover:scale-105">
            <Icon name="mic" size={30} stroke={2.4} />
          </span>
          <span>
            <span className="block text-lg font-extrabold">Take an order</span>
            <span className="block text-sm text-white/80">Just say the shop and items: Hindi, Tamil or English</span>
          </span>
        </span>
      </button>

      <div className="grid grid-cols-3 gap-2">
        <Stat label="Shops today" value={beat ? String(beat.shops.length) : "–"} />
        <Stat label="Orders placed" value={String(placed.length)} />
        <Stat label="Value" value={rupees(placed.reduce((a, o) => a + o.total, 0))} />
      </div>

      <DaySummary query={`rep_id=${repId()}`} audience="rep" />

      <div className="flex items-baseline justify-between px-1 pt-1">
        <h2 className="text-base font-bold">Today's beat</h2>
        {flagged > 0 && <Pill tone="bad" icon="alert">{flagged} need attention</Pill>}
      </div>
      {!beat && [0, 1, 2].map((i) => <div key={i} className="h-20 animate-pulse rounded-2xl bg-white" />)}
      {beat?.shops.map((s, i) => <ShopRow key={s.retailer_id} s={s} i={i} done={placed.some((o) => o.retailer_id === s.retailer_id)} onPick={() => onStart(s)} />)}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <Card className="p-3" as="div">
      <p className="tabular truncate text-lg font-extrabold">{value}</p>
      <p className="text-xs font-medium text-muted">{label}</p>
    </Card>
  );
}

function ShopRow({ s, i, done, onPick }: { s: Shop; i: number; done: boolean; onPick: () => void }) {
  const used = Math.min(100, Math.round((s.outstanding / Math.max(1, s.credit_limit)) * 100));
  const bar = used >= 100 ? "bg-bad" : used >= 80 ? "bg-amber-500" : "bg-emerald-500";
  return (
    <button onClick={onPick} className="animate-rise text-left" style={{ animationDelay: `${i * 40}ms` }}>
      <Card className="flex items-center gap-3 p-4 transition hover:border-slate-300 active:scale-[0.99]" as="div">
        <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl ${done ? "bg-ok-soft text-ok" : "bg-brand-soft text-brand"}`}>
          <Icon name={done ? "check" : "store"} stroke={done ? 2.6 : 2} />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate font-bold">{s.name}</span>
          <span className="flex items-center gap-2 text-xs text-muted">
            {s.area}
            {s.overdue && <Pill tone="bad" className="!px-1.5 !py-0">Overdue</Pill>}
            {s.over_limit && <Pill tone="warn" className="!px-1.5 !py-0">Near limit</Pill>}
          </span>
          <span className="mt-2 flex items-center gap-2">
            <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-100" role="meter" aria-valuenow={used} aria-valuemin={0} aria-valuemax={100} aria-label="Credit used">
              <span className={`block h-full rounded-full ${bar}`} style={{ width: `${used}%` }} />
            </span>
            <span className="tabular text-[11px] font-semibold text-muted">{rupees(s.outstanding)} / {rupees(s.credit_limit)}</span>
          </span>
        </span>
        <Icon name="mic" className="text-brand" />
      </Card>
    </button>
  );
}

/* ---------------- Orders ---------------- */

function OrdersTab({ orders, beat }: { orders: Order[]; beat: Beat | null }) {
  const [open, setOpen] = useState<string | null>(null);
  const names = Object.fromEntries((beat?.shops ?? []).map((s) => [s.retailer_id, s.name]));
  if (orders.length === 0) return <Empty icon="orders" title="No orders yet" hint="Orders you take by voice show up here with their status." />;
  return (
    <div className="flex flex-col gap-3">
      {orders.map((o) => (
        <Card key={o.order_id} className="overflow-hidden" as="article">
          <button onClick={() => setOpen(open === o.order_id ? null : o.order_id)} aria-expanded={open === o.order_id}
            className="flex w-full items-center gap-3 p-4 text-left">
            <span className="min-w-0 flex-1">
              <span className="block truncate font-bold">{names[o.retailer_id] ?? o.retailer_id}</span>
              <span className="text-xs text-muted">{o.order_id} · {time(o.placed_at ?? o.created_at)} · {o.lines.length} item{o.lines.length > 1 ? "s" : ""}</span>
            </span>
            <span className="flex flex-col items-end gap-1">
              <span className="tabular font-bold">{rupees(o.total)}</span>
              <Pill tone={STATUS_TONE[o.status] ?? "neutral"}>{STATUS_LABEL[o.status] ?? o.status}</Pill>
            </span>
          </button>
          {open === o.order_id && (
            <div className="border-t border-line bg-canvas/60 px-4 py-3 text-sm">
              {o.lines.map((l) => (
                <div key={l.sku} className="flex justify-between py-1"><span className="font-mono text-xs text-ink-2">{l.sku}</span><span className="font-semibold">{l.boxes} box</span></div>
              ))}
              {o.delivery_date && <p className="mt-2 flex items-center gap-2 text-xs font-semibold text-ok"><Icon name="truck" size={16} />Delivery {o.delivery_date}</p>}
            </div>
          )}
        </Card>
      ))}
    </div>
  );
}

/* ---------------- Settings ---------------- */

function SettingsTab({ s, update, rep }: { s: Settings; update: (p: Partial<Settings>) => void; rep?: string }) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState<string | null>(null);
  useEffect(() => () => audio.current?.pause(), []);

  function preview(id: string) {
    audio.current?.pause();
    if (playing === id) { setPlaying(null); return; }
    const a = new Audio(`/voices/${id}.wav`);
    a.onended = () => setPlaying(null);
    a.play().catch(() => setPlaying(null));
    audio.current = a;
    setPlaying(id);
  }

  return (
    <div className="flex flex-col gap-5">
      <section>
        <h2 className="mb-1 px-1 text-base font-bold">Agent voice</h2>
        <p className="mb-3 px-1 text-sm text-muted">How the agent sounds when it talks back. Applies from your next order.</p>
        <Card className="divide-y divide-line" as="div" role="radiogroup" aria-label="Agent voice">
          {VOICES.map((vo) => {
            const on = s.voice === vo.id;
            return (
              <div key={vo.id} className="flex items-center gap-3 px-4 py-3">
                <label className="flex min-h-11 flex-1 cursor-pointer items-center gap-3">
                  <input type="radio" name="voice" className="peer sr-only" checked={on} onChange={() => update({ voice: vo.id })} />
                  <span className={`grid h-6 w-6 place-items-center rounded-full border-2 transition peer-focus-visible:outline-3 peer-focus-visible:outline-brand ${on ? "border-brand bg-brand text-white" : "border-slate-300"}`}>
                    {on && <Icon name="check" size={14} stroke={3} />}
                  </span>
                  <span>
                    <span className="block font-semibold">{vo.id}{vo.id === "Kore" && <span className="ml-2 text-xs font-medium text-muted">default</span>}</span>
                    <span className="block text-sm text-muted">{vo.desc}</span>
                  </span>
                </label>
                <button onClick={() => preview(vo.id)} aria-label={`${playing === vo.id ? "Stop" : "Play"} ${vo.id} sample`}
                  className={`grid h-11 w-11 place-items-center rounded-full transition ${playing === vo.id ? "bg-brand text-white" : "bg-brand-soft text-brand hover:bg-blue-100"}`}>
                  <Icon name={playing === vo.id ? "pause" : "play"} size={18} />
                </button>
              </div>
            );
          })}
        </Card>
      </section>

      <section>
        <h2 className="mb-3 px-1 text-base font-bold">Listening</h2>
        <Card className="divide-y divide-line px-4" as="div">
          <Switch checked={s.ptt} onChange={(ptt) => update({ ptt })} label="Noisy shop mode"
            hint="Hold the mic button while you speak. Best when there is a crowd or traffic." />
          <Switch checked={s.ns} onChange={(ns) => update({ ns })} label="Noise suppression"
            hint="Phone filters background noise before sending your voice." />
        </Card>
      </section>

      <section>
        <h2 className="mb-3 px-1 text-base font-bold">Account</h2>
        <Card className="flex items-center gap-3 p-4" as="div">
          <span className="grid h-11 w-11 place-items-center rounded-full bg-slate-100 text-ink-2"><Icon name="user" /></span>
          <span className="flex-1"><span className="block font-semibold">{rep ?? "…"}</span><span className="text-sm text-muted">Field rep · {repId()}</span></span>
        </Card>
      </section>
    </div>
  );
}

/* ---------------- Live session ---------------- */

type V = ReturnType<typeof useVoiceSession>;

function SessionScreen({ v, onClose, onAgain }: { v: V; onClose: () => void; onAgain: () => void }) {
  const on = v.status !== "idle";
  const done = v.order && ["PLACED", "CANCELLED"].includes(v.order.status);
  const [typing, setTyping] = useState(false);
  const [showLog, setShowLog] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [v.captions]);

  const state = v.status === "connecting" ? "Connecting…" : v.status === "reconnecting" ? "Reconnecting…"
    : !on ? "Session ended" : v.agentSpeaking ? "Agent speaking" : v.ptt ? (v.holding ? "Listening…" : "Hold the button to talk") : "Listening…";

  return (
    <div className="flex h-dvh flex-col">
      <header className="bg-ink px-4 pb-4 pt-4 text-white">
        <div className="flex items-center gap-2">
          <button onClick={onClose} aria-label="End session and go back" className="grid h-11 w-11 place-items-center rounded-full hover:bg-white/10">
            <Icon name="back" />
          </button>
          <div className="min-w-0 flex-1">
            <p className="truncate font-bold">{v.order?.shop ?? "New order"}</p>
            <p className="flex items-center gap-1.5 text-xs text-white/70">
              <span className={`h-2 w-2 rounded-full ${on ? (v.status === "live" ? "bg-emerald-400" : "bg-amber-400") : "bg-slate-500"}`} />{state}
            </p>
          </div>
          {v.lang && <span className="inline-flex items-center gap-1 rounded-full bg-white/10 px-2.5 py-1 text-xs font-semibold"><Icon name="languages" size={13} />{v.lang}</span>}
          <LatencyBadge ms={v.latencyMs} dark />
        </div>
      </header>

      {v.error && <p role="alert" className="mx-4 mt-3 flex items-center gap-2 rounded-xl bg-warn-soft px-3 py-2 text-sm font-medium text-warn"><Icon name="alert" size={16} />{v.error}</p>}
      {v.approval && <ApprovalBanner {...v.approval} />}

      <div className="flex-1 overflow-y-auto px-4 pt-3">
        {done ? <PlacedCard order={v.order!} onUndo={() => v.sendText("Haan, ye order cancel kar do")} onAgain={onAgain} onClose={onClose} /> : (
          <>
            {v.order && <DraftCard order={v.order} />}
            <section className="flex flex-col gap-2 py-3" aria-live="polite" aria-label="Conversation">
              {v.captions.length === 0 && on && (
                <div className="mt-6 flex flex-col items-center gap-3 text-center text-muted">
                  <p className="text-sm">Try: <span className="font-semibold text-ink-2">"Gupta Kirana ka order. 10 box Parle-G, 2 peti Maggi."</span></p>
                </div>
              )}
              {v.captions.map((c, i) => (
                <p key={i} className={`max-w-[85%] animate-rise rounded-2xl px-4 py-2.5 text-[15px] leading-snug ${c.role === "user"
                  ? "self-end rounded-br-md bg-brand text-white" : "self-start rounded-bl-md border border-line bg-white"} ${c.final ? "" : "opacity-60"}`}>
                  {units(c.text)}
                </p>
              ))}
              <div ref={end} />
            </section>
            {v.toolLog.length > 0 && (
              <div className="pb-3">
                <button onClick={() => setShowLog(!showLog)} aria-expanded={showLog}
                  className="flex min-h-11 items-center gap-2 text-xs font-semibold text-muted">
                  <Icon name="activity" size={14} />What the agent did ({v.toolLog.length})
                  <Icon name="chevron" size={14} className={`transition ${showLog ? "rotate-90" : ""}`} />
                </button>
                {showLog && (
                  <ol className="mt-1 flex flex-col gap-1 rounded-xl bg-white p-3 text-xs">
                    {v.toolLog.map((t, i) => (
                      <li key={i} className="flex gap-2">
                        <span className={`mt-1 h-1.5 w-1.5 shrink-0 rounded-full ${t.status === "error" ? "bg-bad" : t.status === "ask" ? "bg-amber-500" : "bg-emerald-500"}`} />
                        <span className={t.status === "error" ? "text-bad" : t.status === "ask" ? "text-warn" : "text-ink-2"}>
                          <span className="font-mono font-semibold">{t.name}</span> · {t.ms} ms · {t.summary}
                        </span>
                      </li>
                    ))}
                  </ol>
                )}
              </div>
            )}
          </>
        )}
      </div>

      {!done && (
        <footer className="safe-bottom border-t border-line bg-white px-4 pt-3">
          {typing && on && <TypeBox onSend={v.sendText} />}
          <div className="flex items-center justify-between gap-4 py-2">
            <button onClick={() => setTyping(!typing)} disabled={!on} aria-pressed={typing} aria-label="Type instead"
              className={`grid h-12 w-12 place-items-center rounded-full transition disabled:opacity-40 ${typing ? "bg-brand-soft text-brand" : "bg-slate-100 text-ink-2"}`}>
              <Icon name="keyboard" />
            </button>
            <MicButton v={v} onRestart={onAgain} />
            <button onClick={onClose} aria-label="End session"
              className="grid h-12 w-12 place-items-center rounded-full bg-slate-100 text-bad">
              <Icon name="stop" />
            </button>
          </div>
          <p className="pb-1 text-center text-xs font-semibold text-muted">{state}</p>
        </footer>
      )}
    </div>
  );
}

function MicButton({ v, onRestart }: { v: V; onRestart: () => void }) {
  const on = v.status !== "idle";
  const active = on && (v.ptt ? v.holding : !v.agentSpeaking);
  const base = "relative grid h-20 w-20 select-none place-items-center rounded-full text-white transition";
  if (!on) {
    return <button onClick={onRestart} aria-label="Start again" className={`${base} bg-brand shadow-[var(--shadow-lift)]`}><Icon name="mic" size={32} /></button>;
  }
  const inner = (
    <>
      {active && <span className="animate-ring absolute inset-0 rounded-full bg-brand" aria-hidden="true" />}
      {v.agentSpeaking ? <Bars /> : <Icon name="mic" size={32} stroke={2.2} className="relative" />}
    </>
  );
  if (v.ptt) {
    return (
      <button
        onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); v.press(); }}
        onPointerUp={v.release} onPointerCancel={v.release} onContextMenu={(e) => e.preventDefault()}
        aria-label="Hold to talk" aria-pressed={v.holding}
        className={`${base} touch-none ${v.holding ? "scale-110 bg-accent" : "bg-brand"} shadow-[var(--shadow-lift)]`}>
        {inner}
      </button>
    );
  }
  return (
    <span role="img" aria-label={v.agentSpeaking ? "Agent speaking" : "Listening"}
      className={`${base} ${v.agentSpeaking ? "bg-indigo-600" : "bg-brand"} shadow-[var(--shadow-lift)]`}>
      {inner}
    </span>
  );
}

function Bars() {
  return (
    <span className="relative flex h-8 items-center gap-1" aria-hidden="true">
      {[0, 1, 2, 3].map((i) => <span key={i} className="animate-bar h-full w-1.5 rounded-full bg-white" style={{ animationDelay: `${i * 0.12}s` }} />)}
    </span>
  );
}

function ApprovalBanner({ status, manager, note }: { status: string; manager?: string; note?: string }) {
  const tone = status === "APPROVED" ? "bg-ok-soft text-ok" : status === "REJECTED" ? "bg-bad-soft text-bad" : "bg-warn-soft text-warn";
  const icon: IconName = status === "APPROVED" ? "check" : status === "REJECTED" ? "x" : "clock";
  const text = status === "PENDING" ? `Waiting for ${manager ?? "the manager"}'s approval…` : `${status === "APPROVED" ? "Approved" : "Rejected"}${note ? `: “${note}”` : ""}`;
  return <p role="status" className={`mx-4 mt-3 flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-semibold ${tone}`}><Icon name={icon} size={18} />{text}</p>;
}

function DraftCard({ order }: { order: OrderCard }) {
  return (
    <Card className="sticky top-0 z-10 p-4" aria-label="Current order">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-xs font-bold uppercase tracking-wider text-muted">Order</span>
        <Pill tone={STATUS_TONE[order.status] ?? "neutral"}>{STATUS_LABEL[order.status] ?? order.status}</Pill>
      </div>
      {order.lines.length === 0 && <p className="py-1 text-sm text-muted">No items yet.</p>}
      <ul className="divide-y divide-line">
        {order.lines.map((l) => {
          const stock = order.issues.find((i) => i.data.sku === l.sku && i.code.startsWith("STOCK"));
          return (
            <li key={l.sku} className="flex animate-rise items-start justify-between gap-3 py-2 text-sm">
              <span className="min-w-0">
                <span className="block font-semibold">{l.name}</span>
                <span className="flex flex-wrap items-center gap-1.5 text-xs text-muted">
                  {l.qty}
                  {l.free_boxes > 0 && <Pill tone="ok" icon="gift" className="!py-0">+{l.free_boxes} free</Pill>}
                  {stock && <Pill tone="bad" className="!py-0">{stock.code === "STOCK_OUT" ? "Out of stock" : "Short"}</Pill>}
                </span>
              </span>
              <span className="tabular font-semibold">{rupees(l.line_total)}</span>
            </li>
          );
        })}
      </ul>
      <div className="mt-2 flex items-center justify-between border-t border-line pt-2">
        <span className="flex items-center gap-1.5 text-xs text-muted"><Icon name="truck" size={14} />{order.delivery_date ? `Delivery ${order.delivery_date}` : "Delivery date on placing"}</span>
        <span className="tabular text-lg font-extrabold">{rupees(order.total)}</span>
      </div>
    </Card>
  );
}

function PlacedCard({ order, onUndo, onAgain, onClose }: { order: OrderCard; onUndo: () => void; onAgain: () => void; onClose: () => void }) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const id = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(id); }, []);
  const left = order.cancel_until ? Math.max(0, Math.round((Date.parse(order.cancel_until) - now) / 1000)) : 0;
  const cancelled = order.status === "CANCELLED";
  return (
    <div className="flex flex-col items-center gap-4 py-6 text-center">
      <span className={`grid h-24 w-24 animate-rise place-items-center rounded-full ${cancelled ? "bg-slate-200 text-ink-2" : "bg-emerald-500 text-white shadow-[0_10px_30px_rgb(16_185_129/0.35)]"}`}>
        <Icon name={cancelled ? "undo" : "check"} size={48} stroke={2.6} />
      </span>
      <div>
        <p className="text-2xl font-extrabold">{cancelled ? "Order cancelled" : "Order placed"}</p>
        <p className="mt-1 text-muted">{order.shop} · {order.order_id}</p>
      </div>
      <Card className="w-full p-4 text-left" as="div">
        <ul className="divide-y divide-line text-sm">
          {order.lines.map((l) => <li key={l.sku} className="flex justify-between gap-3 py-2"><span>{l.qty} {l.name}</span><span className="tabular font-semibold">{rupees(l.line_total)}</span></li>)}
        </ul>
        <div className="mt-2 flex justify-between border-t border-line pt-3 text-lg font-extrabold"><span>Total</span><span className="tabular">{rupees(order.total)}</span></div>
        {!cancelled && <p className="mt-2 flex items-center gap-2 text-sm font-semibold text-ok"><Icon name="truck" size={16} />Delivery {order.delivery_date}</p>}
      </Card>
      {!cancelled && left > 0 && (
        <button onClick={onUndo} className="tabular flex min-h-12 items-center gap-2 rounded-xl border border-red-200 bg-white px-5 font-semibold text-bad hover:bg-bad-soft">
          <Icon name="undo" size={18} />Undo · {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}
        </button>
      )}
      <div className="grid w-full grid-cols-2 gap-3">
        <button onClick={onClose} className="min-h-12 rounded-xl border border-line bg-white font-semibold hover:bg-canvas">Done</button>
        <button onClick={onAgain} className="flex min-h-12 items-center justify-center gap-2 rounded-xl bg-brand font-semibold text-white hover:bg-brand-dark">
          <Icon name="mic" size={18} />Next order
        </button>
      </div>
    </div>
  );
}

function TypeBox({ onSend }: { onSend: (t: string) => void }) {
  const [text, setText] = useState("");
  return (
    <form className="flex gap-2 pb-1" onSubmit={(e) => { e.preventDefault(); if (text.trim()) { onSend(text.trim()); setText(""); } }}>
      <label className="sr-only" htmlFor="typebox">Type your message</label>
      <input id="typebox" autoFocus className="min-h-12 flex-1 rounded-xl border border-line bg-canvas px-4 text-base outline-none focus:border-brand focus:bg-white"
        placeholder="Type instead…" value={text} onChange={(e) => setText(e.target.value)} />
      <button type="submit" aria-label="Send" className="grid h-12 w-12 place-items-center rounded-xl bg-brand text-white disabled:opacity-40" disabled={!text.trim()}>
        <Icon name="send" size={18} />
      </button>
    </form>
  );
}
