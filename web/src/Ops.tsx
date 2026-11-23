import { useState } from "react";
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { rupees, usePoll } from "./api";
import { ConsoleHeader } from "./Shell";
import { Card, Empty, Icon, type IconName } from "./ui";

type Event = { event_id: string; kind: string; name: string; ts: string; args_summary?: string;
  result_summary?: string; latency_ms?: number; order_id?: string };
type Metrics = { orders_placed_today: number; automation_rate: number | null; exceptions_caught: number;
  latency_p50_ms: number | null; latency_p90_ms: number | null; cost_per_order_inr: number | null;
  languages: string[]; pending_approvals: number; value_today: number };
type Session = { session_id: string; last_ts: string; order_id: string | null };

const KIND: Record<string, { icon: IconName; dot: string; label: string }> = {
  tool_call: { icon: "zap", dot: "bg-brand-soft text-brand", label: "Tool" },
  approval: { icon: "shield", dot: "bg-accent-soft text-accent", label: "Approval" },
  system: { icon: "activity", dot: "bg-slate-100 text-ink-2", label: "System" },
};
const sec = (ms: number | null | undefined) => (ms == null ? "–" : `${(ms / 1000).toFixed(1)}s`);

export default function Ops({ compact = false }: { compact?: boolean }) {
  const sessions = usePoll<Session[]>("sessions?limit=15", 2000) ?? [];
  const [picked, setPicked] = useState<string | null>(null);
  const sid = picked ?? sessions[0]?.session_id ?? null; // default: follow the latest session
  const events = usePoll<Event[]>(sid ? `events?session_id=${sid}&limit=200` : null, 1000) ?? [];
  const metrics = usePoll<Metrics>("metrics/summary", 3000);
  const shown = events.filter((e) => e.kind !== "turn").reverse(); // newest on top
  const latency = events.filter((e) => e.kind === "turn").map((e, i) => ({ turn: i + 1, s: (e.latency_ms ?? 0) / 1000 }));
  const failed = (e: Event) => e.result_summary && /^[A-Z_]+(:|$)/.test(e.result_summary) && !/^(DRAFT|READY|PLACED|PENDING_APPROVAL|CANCELLED)/.test(e.result_summary);

  const picker = (
    <label className="flex items-center gap-2 text-sm">
      <span className={compact ? "text-muted" : "text-white/60"}>Session</span>
      <select className={`min-h-9 rounded-lg px-2 text-sm font-semibold ${compact ? "border border-line bg-white" : "bg-white/10 text-white [&>option]:text-ink"}`}
        value={sid ?? ""} onChange={(e) => setPicked(e.target.value || null)}>
        {sessions.map((s) => <option key={s.session_id} value={s.session_id}>{s.session_id}{s.order_id ? ` · ${s.order_id}` : ""}</option>)}
      </select>
    </label>
  );

  return (
    <div className={compact ? "flex h-full flex-col" : "min-h-dvh"}>
      <ConsoleHeader compact={compact} title={compact ? "Agent activity" : "Operations"} sub={compact ? "Live tool calls" : "Live agent activity and today's numbers"} right={picker} />
      <main className={`mx-auto flex w-full flex-col gap-4 ${compact ? "min-h-0 flex-1 p-3" : "max-w-6xl p-5"}`}>
        {!compact && metrics && (
          <section className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6" aria-label="Today's numbers">
            <Tile icon="orders" label="Orders today" value={String(metrics.orders_placed_today)} sub={rupees(metrics.value_today)} />
            <Tile icon="zap" label="Fully automatic" value={metrics.automation_rate == null ? "–" : `${Math.round(metrics.automation_rate * 100)}%`} sub="no human step" />
            <Tile icon="shield" label="Exceptions caught" value={String(metrics.exceptions_caught)} sub={`${metrics.pending_approvals} awaiting manager`} />
            <Tile icon="clock" label="Reply time p50" value={sec(metrics.latency_p50_ms)} sub={`p90 ${sec(metrics.latency_p90_ms)}`} />
            <Tile icon="rupee" label="Cost per order" value={metrics.cost_per_order_inr == null ? "–" : `₹${metrics.cost_per_order_inr}`} sub="measured in Phase 8" />
            <Tile icon="languages" label="Languages" value={String(metrics.languages.length || "–")} sub={metrics.languages.join(", ") || "none yet"} />
          </section>
        )}

        <div className={compact ? "min-h-0 flex-1" : "grid gap-4 lg:grid-cols-[1fr_380px]"}>
          <Card className={`flex min-h-0 flex-col ${compact ? "h-full" : ""}`} as="section" aria-label="Event timeline">
            {!compact && <h2 className="border-b border-line px-4 py-3 text-sm font-bold">Timeline <span className="font-medium text-muted">· newest first</span></h2>}
            <ol className={`flex flex-col overflow-y-auto ${compact ? "h-full" : "max-h-[62vh]"}`}>
              {shown.length === 0 && <li><Empty icon="activity" title="No actions yet" hint="Start an order in the rep app and every agent action shows up here." /></li>}
              {shown.map((e) => {
                const k = KIND[e.kind] ?? KIND.system;
                const bad = failed(e);
                return (
                  <li key={e.event_id} className="flex animate-rise gap-3 border-b border-line/70 px-4 py-2.5 last:border-0">
                    <span className={`mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg ${bad ? "bg-warn-soft text-warn" : k.dot}`}><Icon name={bad ? "alert" : k.icon} size={15} /></span>
                    <div className="min-w-0 flex-1 text-sm">
                      <div className="flex items-baseline gap-2">
                        <span className="font-mono font-semibold">{e.name}</span>
                        {e.latency_ms != null && <span className="tabular text-xs text-muted">{e.latency_ms} ms</span>}
                        <span className="tabular ml-auto text-xs text-muted">{new Date(e.ts).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</span>
                      </div>
                      {e.args_summary && <div className="truncate font-mono text-xs text-muted" title={e.args_summary}>{e.args_summary}</div>}
                      {e.result_summary && <div className={`truncate text-xs ${bad ? "font-semibold text-warn" : "text-ink-2"}`} title={e.result_summary}>→ {e.result_summary}</div>}
                    </div>
                  </li>
                );
              })}
            </ol>
          </Card>

          {!compact && (
            <Card className="p-4" as="section" aria-label="Reply time per turn">
              <h2 className="text-sm font-bold">Reply time per turn</h2>
              <p className="mb-3 text-xs text-muted">Seconds from end of speech to first audio. Dashed line: 1 s target.</p>
              {latency.length === 0 ? <Empty icon="clock" title="No turns yet" /> : (
                <ResponsiveContainer width="100%" height={240}>
                  <LineChart data={latency} margin={{ top: 8, right: 8, bottom: 4, left: -16 }}>
                    <CartesianGrid stroke="#eef1f5" vertical={false} />
                    <XAxis dataKey="turn" fontSize={11} tickLine={false} axisLine={{ stroke: "#e2e8f0" }} stroke="#64748b" />
                    <YAxis fontSize={11} tickLine={false} axisLine={false} stroke="#64748b" domain={[0, "auto"]} unit="s" />
                    <ReferenceLine y={1} stroke="#15803d" strokeDasharray="4 4" />
                    <Tooltip cursor={{ stroke: "#94a3b8", strokeDasharray: "3 3" }}
                      formatter={(v) => [`${Number(v).toFixed(2)} s`, "Reply time"]} labelFormatter={(t) => `Turn ${t}`}
                      contentStyle={{ borderRadius: 12, border: "1px solid #e2e8f0", fontSize: 12 }} />
                    <Line type="monotone" dataKey="s" stroke="#2563eb" strokeWidth={2} isAnimationActive={false}
                      dot={{ r: 4, fill: "#2563eb", stroke: "#fff", strokeWidth: 2 }} activeDot={{ r: 6, stroke: "#fff", strokeWidth: 2 }} />
                  </LineChart>
                </ResponsiveContainer>
              )}
            </Card>
          )}
        </div>
      </main>
    </div>
  );
}

function Tile({ icon, label, value, sub }: { icon: IconName; label: string; value: string; sub: string }) {
  return (
    <Card className="p-4" as="div">
      <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-muted"><Icon name={icon} size={15} />{label}</div>
      <div className="tabular truncate text-2xl font-extrabold">{value}</div>
      <div className="truncate text-xs text-muted" title={sub}>{sub}</div>
    </Card>
  );
}
