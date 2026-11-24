import { useRef, useState } from "react";
import type { Settings } from "./settings";

export type Caption = { role: "user" | "agent"; text: string; final: boolean };
export type ToolLog = { name: string; status: string; ms: number; summary: string };
export type OrderLine = { sku: string; name: string; qty: string; line_total: number; free_boxes: number; offer: string | null };
export type OrderCard = {
  order_id: string; status: string; shop: string; lines: OrderLine[]; total: number; delivery_date: string;
  cancel_until: string | null; issues: { code: string; severity: string; data: Record<string, unknown> }[];
};
export type Approval = { id: string; status: string; manager?: string; note?: string };
type Status = "idle" | "connecting" | "live" | "reconnecting";
type Shop = { retailer_id: string; name: string };

const SILENCE_RMS = 0.015; // ponytail: fixed loudness gate; tune per phone/noise in Phase 7
const SILENCE_MS = 300;
const LANG: Record<string, string> = { hi: "Hinglish", "hi-IN": "Hinglish", ta: "Tamil-English", "ta-IN": "Tamil-English",
  en: "English", "en-IN": "English" };

const PTT_TAIL_MS = 250; // keep sending briefly after release so the last syllable isn't clipped

export function useVoiceSession(repId: string, settings: Settings) {
  const [status, setStatus] = useState<Status>("idle");
  const [holding, setHolding] = useState(false);
  const [agentSpeaking, setAgentSpeaking] = useState(false);
  const [captions, setCaptions] = useState<Caption[]>([]);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [order, setOrder] = useState<OrderCard | null>(null);
  const [toolLog, setToolLog] = useState<ToolLog[]>([]);
  const [approval, setApproval] = useState<Approval | null>(null);
  const [lang, setLang] = useState<string | null>(null);
  const r = useRef<{
    ws?: WebSocket; mic?: MediaStream; capCtx?: AudioContext; playCtx?: AudioContext; player?: AudioWorkletNode;
    sessionId: string; ended: boolean; speaking: boolean; lastLoud: number; speechEnd: number | null; shop?: Shop;
    ptt: boolean; sending: boolean; voice: string; agentOn: boolean;
  }>({ sessionId: "", ended: true, speaking: false, lastLoud: 0, speechEnd: null, ptt: false, sending: false,
    voice: "Kore", agentOn: false });

  function agent(on: boolean) {
    if (r.current.agentOn !== on) { r.current.agentOn = on; setAgentSpeaking(on); }
  }

  function addCaption(c: Caption) {
    setCaptions((cs) => {
      const last = cs[cs.length - 1];
      if (last && last.role === c.role && !last.final) {
        // partial chunks append; the final event carries the full sentence and replaces them
        return [...cs.slice(0, -1), { ...c, text: c.final ? c.text : last.text + c.text }];
      }
      return [...cs, c];
    });
  }

  function connect() {
    const s = r.current;
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const q = new URLSearchParams({ voice: s.voice, ...(s.ptt ? { ptt: "1" } : {}) });
    const ws = new WebSocket(`${proto}://${location.host}/ws/${repId}/${s.sessionId}?${q}`);
    ws.binaryType = "arraybuffer";
    ws.onopen = () => {
      setStatus("live");
      if (s.shop) { // tapped from the beat list: tell the agent which shop, once
        ws.send(JSON.stringify({ type: "start", retailer_id: s.shop.retailer_id, shop: s.shop.name }));
        s.shop = undefined;
      }
    };
    ws.onmessage = (e) => {
      if (e.data instanceof ArrayBuffer) {
        if (s.speechEnd !== null) {
          const ms = Math.round(performance.now() - s.speechEnd);
          s.speechEnd = null;
          setLatencyMs(ms);
          ws.send(JSON.stringify({ type: "latency", ms }));
        }
        s.player?.port.postMessage(e.data, [e.data]);
        agent(true);
        return;
      }
      const m = JSON.parse(e.data);
      if (m.type === "transcript") {
        addCaption({ role: m.role, text: m.text, final: m.final });
        if (m.lang) setLang(LANG[m.lang] ?? m.lang);
      } else if (m.type === "interrupted") { s.player?.port.postMessage("clear"); agent(false); }
      else if (m.type === "turn_complete") { s.player?.port.postMessage("flush"); setTimeout(() => agent(false), 600); } // let the buffered audio finish
      else if (m.type === "order") setOrder(m.order);
      else if (m.type === "tool") setToolLog((l) => [...l.slice(-19), m]);
      else if (m.type === "approval") setApproval((a) => ({ ...a, ...m }));
    };
    ws.onclose = () => {
      if (s.ended) return;
      setStatus("reconnecting"); // same session_id, so the server-side session (and draft) survives
      setTimeout(() => !s.ended && connect(), 1000);
    };
    s.ws = ws;
  }

  async function start(shop?: Shop) {
    const s = r.current;
    s.ended = false;
    s.sessionId = Date.now().toString(36);
    s.shop = shop;
    s.ptt = settings.ptt; // fixed for the session: the server picks speech detection and voice at connect time
    s.voice = settings.voice;
    setStatus("connecting");
    setCaptions([]);
    setOrder(null);
    setToolLog([]);
    setApproval(null);
    setLatencyMs(null);

    s.playCtx = new AudioContext({ sampleRate: 24000 });
    await s.playCtx.audioWorklet.addModule("/worklets/pcm-player.js");
    s.player = new AudioWorkletNode(s.playCtx, "pcm-player");
    s.player.connect(s.playCtx.destination);

    setError(null);
    connect();
    try {
      await startMic();
    } catch (e) {
      setError(`Mic unavailable (${(e as Error).name}). Typing still works.`);
    }
  }

  async function startMic() {
    const s = r.current;
    s.mic = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: settings.ns,
        autoGainControl: true, channelCount: 1 },
    });
    s.capCtx = new AudioContext({ sampleRate: 16000 }); // browser resamples the mic to 16 kHz
    await s.capCtx.audioWorklet.addModule("/worklets/pcm-capture.js");
    const cap = new AudioWorkletNode(s.capCtx, "pcm-capture");
    s.capCtx.createMediaStreamSource(s.mic).connect(cap);
    cap.port.onmessage = (e: MessageEvent<{ pcm: ArrayBuffer; rms: number }>) => {
      if (s.ptt) { // only the held button's audio goes up; latency is measured from release
        if (s.sending && s.ws?.readyState === WebSocket.OPEN) s.ws.send(e.data.pcm);
        return;
      }
      const now = performance.now();
      if (e.data.rms > SILENCE_RMS) {
        s.speaking = true;
        s.lastLoud = now;
      } else if (s.speaking && now - s.lastLoud > SILENCE_MS) {
        s.speaking = false;
        s.speechEnd = now - SILENCE_MS;
      }
      if (s.ws?.readyState === WebSocket.OPEN) s.ws.send(e.data.pcm);
    };
  }

  function stop() {
    const s = r.current;
    s.ended = true;
    if (s.ws?.readyState === WebSocket.OPEN) s.ws.send(JSON.stringify({ type: "end" }));
    s.ws?.close();
    s.mic?.getTracks().forEach((t) => t.stop());
    s.capCtx?.close();
    s.playCtx?.close();
    agent(false);
    setHolding(false);
    s.sending = false;
    setStatus("idle");
  }

  function clear() { // back to the home screen after a finished session
    setOrder(null);
    setCaptions([]);
    setToolLog([]);
    setApproval(null);
    setLatencyMs(null);
    setError(null);
  }

  function press() {
    const s = r.current;
    if (!s.ptt || s.sending || s.ws?.readyState !== WebSocket.OPEN) return;
    s.player?.port.postMessage("clear"); // barge-in: stop the agent's voice at once
    agent(false);
    s.ws.send(JSON.stringify({ type: "activity_start" }));
    s.sending = true;
    setHolding(true);
  }

  function release() {
    const s = r.current;
    if (!s.sending) return;
    setHolding(false);
    setTimeout(() => {
      s.sending = false;
      s.speechEnd = performance.now();
      if (s.ws?.readyState === WebSocket.OPEN) s.ws.send(JSON.stringify({ type: "activity_end" }));
    }, PTT_TAIL_MS);
  }

  function sendText(text: string) {
    r.current.ws?.send(JSON.stringify({ type: "text", text }));
    addCaption({ role: "user", text, final: true });
  }

  return { status, captions, latencyMs, error, order, toolLog, approval, lang, start, stop, sendText, clear,
    ptt: r.current.ptt, holding, press, release, agentSpeaking };
}
