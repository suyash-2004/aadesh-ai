import { useEffect, useRef, useState } from "react";
import { post, rupees, usePoll } from "./api";
import { ConsoleHeader } from "./Shell";
import { DaySummary } from "./Summary";
import { Card, Empty, Icon, Pill, STATUS_LABEL, STATUS_TONE, time, type IconName } from "./ui";

type Approval = {
  approval_id: string; type: string; status: string; note: string; created_at: string; decided_at: string | null;
  shop: string; rep: string; order_total: number; outstanding: number; credit_limit: number;
  oldest_overdue_days: number; order_status: string; details: Record<string, unknown>; decided_by_name: string | null;
};

const REASON: Record<string, { label: string; icon: IconName }> = {
  CREDIT_LIMIT: { label: "Over credit limit", icon: "rupee" },
  OVERDUE: { label: "Overdue bill", icon: "clock" },
  DISCOUNT: { label: "Extra discount", icon: "gift" },
};

function beep() { // short alert, no audio file needed
  try {
    const ctx = new AudioContext();
    const o = ctx.createOscillator();
    o.frequency.value = 880;
    o.connect(ctx.destination);
    o.start();
    o.stop(ctx.currentTime + 0.15);
  } catch { /* autoplay blocked until the manager clicks once */ }
}

export default function Manager({ compact = false }: { compact?: boolean }) {
  const raw = usePoll<Approval[]>("approvals?manager_id=mgr1", 1500);
  const all = raw ?? [];
  const [tab, setTab] = useState<"pending" | "history">("pending");
  const [toast, setToast] = useState<string | null>(null);
  const seen = useRef<Set<string> | null>(null);
  const pending = all.filter((a) => a.status === "PENDING");
  const decided = all.filter((a) => a.status !== "PENDING").reverse();

  useEffect(() => {
    if (!raw) return; // first data is the baseline, not "new"
    const ids = new Set(pending.map((a) => a.approval_id));
    if (seen.current) {
      const fresh = pending.filter((a) => !seen.current!.has(a.approval_id));
      if (fresh.length) {
        beep();
        setToast(`New request from ${fresh[0].rep}: ${fresh[0].shop}`);
        setTimeout(() => setToast(null), 4000);
      }
    }
    seen.current = ids;
  }, [raw === null, pending.map((a) => a.approval_id).join()]); // eslint-disable-line react-hooks/exhaustive-deps

  const list = tab === "pending" ? pending : decided;
  const tabs = (
    <div className={`flex gap-1 rounded-xl p-1 ${compact ? "bg-slate-100" : "bg-white/10"}`} role="tablist" aria-label="Approvals">
      {(["pending", "history"] as const).map((t) => (
        <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}
          className={`flex min-h-9 items-center gap-2 rounded-lg px-3 text-sm font-semibold transition ${tab === t
            ? (compact ? "bg-white text-ink shadow-sm" : "bg-white text-ink") : (compact ? "text-muted" : "text-white/70 hover:text-white")}`}>
          {t === "pending" ? "Pending" : "History"}
          {t === "pending" && pending.length > 0 && <span className="grid h-5 min-w-5 place-items-center rounded-full bg-accent px-1 text-[11px] text-white">{pending.length}</span>}
        </button>
      ))}
    </div>
  );

  return (
    <div className={compact ? "flex h-full flex-col" : "min-h-dvh"}>
      <ConsoleHeader compact={compact} title="Approvals" sub="Area manager · Anil" right={tabs} />
      {toast && (
        <p role="status" className="fixed inset-x-0 top-3 z-50 mx-auto flex w-fit max-w-[90vw] animate-[slidedown_.3s_ease-out] items-center gap-2 rounded-full bg-ink px-4 py-2.5 text-sm font-semibold text-white shadow-2xl">
          <Icon name="bell" size={16} />{toast}
        </p>
      )}
      <main className={`mx-auto flex w-full flex-col gap-4 ${compact ? "flex-1 overflow-y-auto p-3" : "max-w-5xl p-5"}`}>
        {!compact && (
          <div className="grid grid-cols-3 gap-3">
            <Kpi label="Waiting for you" value={pending.length} tone="text-accent" />
            <Kpi label="Approved" value={decided.filter((a) => a.status === "APPROVED").length} tone="text-ok" />
            <Kpi label="Rejected" value={decided.filter((a) => a.status === "REJECTED").length} tone="text-bad" />
          </div>
        )}
        {!compact && <DaySummary query="manager_id=mgr1" audience="manager" />}
        {list.length === 0 && (
          <Card as="div"><Empty icon={tab === "pending" ? "shield" : "clock"} title={tab === "pending" ? "All clear" : "No decisions yet"}
            hint={tab === "pending" ? "New requests from reps appear here with a sound." : "Approved and rejected requests show up here."} /></Card>
        )}
        <div className={`grid gap-3 ${compact ? "" : "md:grid-cols-2"}`}>
          {list.map((a) => <ApprovalCard key={a.approval_id} a={a} />)}
        </div>
      </main>
    </div>
  );
}

function Kpi({ label, value, tone }: { label: string; value: number; tone: string }) {
  return (
    <Card className="p-4" as="div">
      <p className={`tabular text-3xl font-extrabold ${tone}`}>{value}</p>
      <p className="text-sm font-medium text-muted">{label}</p>
    </Card>
  );
}

function ApprovalCard({ a }: { a: Approval }) {
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState<"APPROVE" | "REJECT" | null>(null);
  const after = a.outstanding + (a.order_status === "PENDING_APPROVAL" ? a.order_total : 0);
  const over = after - a.credit_limit;
  const used = Math.min(100, Math.round((after / Math.max(1, a.credit_limit)) * 100));
  const reason = REASON[a.type] ?? { label: a.type, icon: "alert" as IconName };
  const decide = async (decision: "APPROVE" | "REJECT") => {
    setBusy(decision);
    await post(`approvals/${a.approval_id}/decide`, { decision, note, by: "mgr1" });
  };
  const pending = a.status === "PENDING";
  return (
    <Card as="article" className={`flex animate-rise flex-col gap-4 p-5 ${pending ? "border-l-4 border-l-accent" : ""}`}>
      <div className="flex items-start gap-3">
        <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-accent-soft text-accent"><Icon name={reason.icon} /></span>
        <div className="min-w-0 flex-1">
          <h2 className="truncate text-lg font-extrabold">{a.shop}</h2>
          <p className="text-sm text-muted">Rep {a.rep} · {time(a.created_at)}</p>
        </div>
        <Pill tone="accent">{reason.label}</Pill>
      </div>

      <div className="grid grid-cols-3 gap-2 rounded-xl bg-canvas p-3 text-center">
        <Fig label="This order" value={rupees(a.order_total)} strong />
        <Fig label="Balance" value={rupees(a.outstanding)} />
        <Fig label="Limit" value={rupees(a.credit_limit)} />
      </div>

      {a.type === "CREDIT_LIMIT" && (
        <div>
          <div className="mb-1 flex justify-between text-xs font-semibold">
            <span className="text-muted">Credit used after this order</span>
            <span className={over > 0 ? "text-bad" : "text-ok"}>{over > 0 ? `${rupees(over)} over` : `${used}%`}</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-slate-100" role="meter" aria-valuenow={used} aria-valuemin={0} aria-valuemax={100} aria-label="Credit used">
            <div className={`h-full rounded-full ${over > 0 ? "bg-bad" : "bg-amber-500"}`} style={{ width: `${used}%` }} />
          </div>
        </div>
      )}
      {a.oldest_overdue_days > 0 && (
        <p className="flex items-center gap-2 text-sm font-semibold text-warn"><Icon name="clock" size={16} />Oldest bill unpaid for {a.oldest_overdue_days} days</p>
      )}

      {pending ? (
        <div className="flex flex-col gap-2">
          <label className="text-xs font-semibold text-muted" htmlFor={`note-${a.approval_id}`}>Note to the rep (optional)</label>
          <input id={`note-${a.approval_id}`} className="min-h-11 rounded-xl border border-line px-3 outline-none focus:border-brand"
            placeholder="e.g. OK this once, collect cheque" value={note} onChange={(e) => setNote(e.target.value)} />
          <div className="grid grid-cols-2 gap-2">
            <button disabled={!!busy} onClick={() => decide("REJECT")}
              className="flex min-h-12 items-center justify-center gap-2 rounded-xl border border-red-200 font-bold text-bad transition hover:bg-bad-soft disabled:opacity-50">
              <Icon name="x" size={18} stroke={2.6} />{busy === "REJECT" ? "Rejecting…" : "Reject"}
            </button>
            <button disabled={!!busy} onClick={() => decide("APPROVE")}
              className="flex min-h-12 items-center justify-center gap-2 rounded-xl bg-emerald-600 font-bold text-white shadow-sm transition hover:bg-emerald-700 disabled:opacity-50">
              <Icon name="check" size={18} stroke={2.6} />{busy === "APPROVE" ? "Approving…" : "Approve"}
            </button>
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap items-center gap-2 border-t border-line pt-3 text-sm">
          <Pill tone={STATUS_TONE[a.status]} icon={a.status === "APPROVED" ? "check" : "x"}>{STATUS_LABEL[a.status]}</Pill>
          <span className="text-muted">by {a.decided_by_name} · {time(a.decided_at)}</span>
          <span className="ml-auto"><Pill tone={STATUS_TONE[a.order_status] ?? "neutral"}>Order {STATUS_LABEL[a.order_status] ?? a.order_status}</Pill></span>
          {a.note && <p className="w-full italic text-ink-2">“{a.note}”</p>}
        </div>
      )}
    </Card>
  );
}

function Fig({ label, value, strong = false }: { label: string; value: string; strong?: boolean }) {
  return (
    <div>
      <p className={`tabular ${strong ? "text-base font-extrabold" : "text-sm font-bold text-ink-2"}`}>{value}</p>
      <p className="text-[11px] font-medium text-muted">{label}</p>
    </div>
  );
}
