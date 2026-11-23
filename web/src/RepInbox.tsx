import { useEffect, useState } from "react";
import { rupees, usePoll } from "./api";
import { Card, Empty, Icon, Pill, time } from "./ui";

// Manager decisions for this rep, independent of any voice session: polls the DMS, drops a banner from the top
// for each new decision, and lists them in the Inbox tab (with the manager's note).
export type Decision = {
  approval_id: string; order_id: string; type: string; status: string; note: string; decided_at: string | null;
  decided_by_name: string | null; shop: string; order_total: number; order_status: string;
  delivery_date: string | null; lines: { name: string; qty: string }[];
};

const REASON: Record<string, string> = { CREDIT_LIMIT: "Credit limit", OVERDUE: "Overdue bill", DISCOUNT: "Extra discount" };

function loadSeen(key: string): Set<string> | null {
  try {
    const v = localStorage.getItem(key);
    return v ? new Set(JSON.parse(v)) : null;
  } catch { return null; }
}

function saveSeen(key: string, seen: Set<string>) {
  try { localStorage.setItem(key, JSON.stringify([...seen])); } catch { /* private mode: in-memory only */ }
}

export function useDecisions(repId: string) {
  const all = usePoll<Decision[]>(`approvals?rep_id=${repId}`, 2000);
  const key = `aadesh.seen.${repId}`;
  const [seen, setSeen] = useState<Set<string> | null>(null);
  const [toast, setToast] = useState<Decision | null>(null);
  const decided = (all ?? []).filter((a) => a.status !== "PENDING").reverse();
  const pending = (all ?? []).filter((a) => a.status === "PENDING");

  useEffect(() => {
    if (!all) return;
    let s = seen ?? loadSeen(key);
    if (!s) s = new Set(decided.map((d) => d.approval_id)); // first ever load: old decisions aren't "new"
    const fresh = decided.find((d) => !s!.has(d.approval_id));
    if (fresh && !toast) {
      setToast(fresh);
      try { navigator.vibrate?.(200); } catch { /* not supported */ }
    }
    if (!seen) setSeen(s);
  }, [all]); // eslint-disable-line react-hooks/exhaustive-deps

  function markSeen(d: Decision) {
    const s = new Set(seen ?? []);
    s.add(d.approval_id);
    setSeen(s);
    saveSeen(key, s);
    if (toast?.approval_id === d.approval_id) setToast(null);
  }

  const unseen = seen ? decided.filter((d) => !seen.has(d.approval_id)).length : 0;
  return { decided, pending, seen, toast, unseen, markSeen, dismiss: () => toast && markSeen(toast) };
}

export function DecisionToast({ d, onOpen, onDismiss }: { d: Decision; onOpen: () => void; onDismiss: () => void }) {
  const ok = d.status === "APPROVED";
  return (
    <div role="alert" className="fixed inset-x-0 top-0 z-50 mx-auto max-w-md animate-[slidedown_.3s_ease-out] p-3">
      <div className={`flex items-center gap-3 rounded-2xl p-3 text-white shadow-2xl ${ok ? "bg-emerald-600" : "bg-red-600"}`}>
        <span className="grid h-10 w-10 place-items-center rounded-full bg-white/20"><Icon name={ok ? "check" : "x"} size={22} stroke={2.6} /></span>
        <button className="min-h-11 flex-1 text-left" onClick={onOpen}>
          <span className="block font-bold">{ok ? "Approved" : "Rejected"} · {d.shop}</span>
          <span className="block text-sm opacity-90">{d.decided_by_name} · tap to see {d.note ? "the note" : "details"}</span>
        </button>
        <button onClick={onDismiss} aria-label="Dismiss" className="grid h-11 w-11 place-items-center rounded-full hover:bg-white/15">
          <Icon name="x" />
        </button>
      </div>
    </div>
  );
}

export function InboxTab({ inbox, onOpen }: { inbox: ReturnType<typeof useDecisions>; onOpen: (d: Decision) => void }) {
  const { decided, pending, seen } = inbox;
  return (
    <div className="flex flex-col gap-3">
      {pending.length > 0 && (
        <Card className="flex items-center gap-3 border-amber-200 bg-warn-soft p-4">
          <Icon name="clock" className="text-warn" />
          <p className="text-sm font-semibold text-warn">{pending.length} order{pending.length > 1 ? "s" : ""} waiting for the manager</p>
        </Card>
      )}
      {decided.length === 0 && <Empty icon="bell" title="No decisions yet" hint="When the manager approves or rejects one of your orders, it shows up here." />}
      {decided.map((d) => {
        const ok = d.status === "APPROVED";
        const fresh = seen && !seen.has(d.approval_id);
        return (
          <button key={d.approval_id} onClick={() => onOpen(d)} className="text-left">
            <Card className="flex items-center gap-3 p-4 transition hover:border-slate-300 active:scale-[0.99]" as="div">
              <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-full ${ok ? "bg-ok-soft text-ok" : "bg-bad-soft text-bad"}`}>
                <Icon name={ok ? "check" : "x"} stroke={2.6} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex items-center gap-2 font-bold">{d.shop}{fresh && <span className="h-2 w-2 rounded-full bg-accent" aria-label="new" />}</span>
                <span className="block truncate text-sm text-muted">
                  {ok ? "Approved" : "Rejected"} by {d.decided_by_name} · {REASON[d.type] ?? d.type}
                </span>
              </span>
              <span className="text-right">
                <span className="tabular block font-semibold">{rupees(d.order_total)}</span>
                <span className="text-xs text-muted">{time(d.decided_at)}</span>
              </span>
            </Card>
          </button>
        );
      })}
    </div>
  );
}

export function DecisionSheet({ d, onClose }: { d: Decision; onClose: () => void }) {
  const ok = d.status === "APPROVED";
  return (
    <div className="fixed inset-0 z-40 flex items-end bg-slate-900/50 backdrop-blur-[2px]" onClick={onClose}>
      <section role="dialog" aria-modal="true" aria-label="Approval decision" onClick={(e) => e.stopPropagation()}
        className="safe-bottom mx-auto max-h-[85dvh] w-full max-w-md animate-rise overflow-y-auto rounded-t-3xl bg-white p-5">
        <div className="mx-auto mb-4 h-1.5 w-10 rounded-full bg-slate-200" aria-hidden="true" />
        <div className="flex items-center gap-3">
          <span className={`grid h-12 w-12 place-items-center rounded-full ${ok ? "bg-ok-soft text-ok" : "bg-bad-soft text-bad"}`}>
            <Icon name={ok ? "check" : "x"} size={24} stroke={2.6} />
          </span>
          <div>
            <p className={`text-xl font-extrabold ${ok ? "text-ok" : "text-bad"}`}>{ok ? "Approved" : "Rejected"}</p>
            <p className="text-sm text-muted">{d.shop} · {d.order_id}</p>
          </div>
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <Pill icon="shield">{REASON[d.type] ?? d.type}</Pill>
          <Pill icon="user">{d.decided_by_name}{d.decided_at ? ` · ${time(d.decided_at)}` : ""}</Pill>
        </div>
        <blockquote className="mt-4 rounded-2xl bg-canvas p-4 text-ink-2">{d.note ? `“${d.note}”` : "No message from the manager."}</blockquote>
        <ul className="mt-4 divide-y divide-line">
          {d.lines.map((l) => <li key={l.name} className="flex justify-between py-2 text-sm"><span>{l.name}</span><span className="font-semibold">{l.qty}</span></li>)}
        </ul>
        <p className="mt-2 flex justify-between border-t border-line pt-3 font-bold"><span>Total</span><span className="tabular">{rupees(d.order_total)}</span></p>
        <p className={`mt-4 rounded-xl p-3 text-sm font-semibold ${d.order_status === "PLACED" ? "bg-ok-soft text-ok" : "bg-warn-soft text-warn"}`}>
          {d.order_status === "PLACED" ? `Order placed · delivery ${d.delivery_date}` : d.order_status === "DRAFT" ? "Back in draft: reduce the order or take cash on delivery." : `Order ${d.order_status}`}
        </p>
        <button onClick={onClose} className="mt-4 min-h-12 w-full rounded-xl border border-line font-semibold hover:bg-canvas">Close</button>
      </section>
    </div>
  );
}
