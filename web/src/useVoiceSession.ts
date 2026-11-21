import { useRef, useState } from "react";

export type Caption = { role: "user" | "agent"; text: string; final: boolean };
export type ToolLog = { name: string; status: string; ms: number; summary: string };
export type OrderLine = { sku: string; name: string; qty: string; line_total: number; free_boxes: number; offer: string | null };
export type OrderCard = {
  order_id: string; status: string; shop: string; lines: OrderLine[]; total: number; delivery_date: string;
  issues: { code: string; severity: string; data: Record<string, unknown> }[];
};
type Status = "idle" | "connecting" | "live" | "reconnecting";

const SILENCE_RMS = 0.015; // ponytail: fixed loudness gate; tune per phone/noise in Phase 7
const SILENCE_MS = 300;

export function useVoiceSession(repId = "rep1") {
  const [status, setStatus] = useState<Status>("idle");
  const [captions, setCaptions] = useState<Caption[]>([]);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [order, setOrder] = useState<OrderCard | null>(null);
  const [toolLog, setToolLog] = useState<ToolLog[]>([]);
  const r = useRef<{
    ws?: WebSocket; mic?: MediaStream; capCtx?: AudioContext; playCtx?: AudioContext; player?: AudioWorkletNode;
    sessionId: string; ended: boolean; speaking: boolean; lastLoud: number; speechEnd: number | null;
  }>({ sessionId: "", ended: true, speaking: false, lastLoud: 0, speechEnd: null });

  function addCaption(c: Caption) {
    setCaptions((cs) => {
      const last = cs[cs.length - 1];
      if (last && last.role === c.role && !last.final) {
        // partial chunks append; the final event carries the full sentence and replaces them
        const merged = { ...c, text: c.final ? c.text : last.text + c.text };
        return [...cs.slice(0, -1), merged];
      }
      return [...cs, c];
    });
  }

  function connect() {
    const s = r.current;
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${location.host}/ws/${repId}/${s.sessionId}`);
    ws.binaryType = "arraybuffer";
    ws.onopen = () => setStatus("live");
    ws.onmessage = (e) => {
      if (e.data instanceof ArrayBuffer) {
        if (s.speechEnd !== null) {
          const ms = Math.round(performance.now() - s.speechEnd);
          s.speechEnd = null;
          setLatencyMs(ms);
          ws.send(JSON.stringify({ type: "latency", ms }));
        }
        s.player?.port.postMessage(e.data, [e.data]);
        return;
      }
      const m = JSON.parse(e.data);
      if (m.type === "transcript") addCaption({ role: m.role, text: m.text, final: m.final });
      else if (m.type === "interrupted") s.player?.port.postMessage("clear");
      else if (m.type === "order") setOrder(m.order);
      else if (m.type === "tool") setToolLog((l) => [...l.slice(-19), m]);
    };
    ws.onclose = () => {
      if (s.ended) return;
      setStatus("reconnecting"); // same session_id, so the server-side session (and draft) survives
      setTimeout(() => !s.ended && connect(), 1000);
    };
    s.ws = ws;
  }

  async function start() {
    const s = r.current;
    s.ended = false;
    s.sessionId = Date.now().toString(36);
    setStatus("connecting");
    setCaptions([]);
    setOrder(null);
    setToolLog([]);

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
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
    });
    s.capCtx = new AudioContext({ sampleRate: 16000 }); // browser resamples the mic to 16 kHz
    await s.capCtx.audioWorklet.addModule("/worklets/pcm-capture.js");
    const cap = new AudioWorkletNode(s.capCtx, "pcm-capture");
    s.capCtx.createMediaStreamSource(s.mic).connect(cap);
    cap.port.onmessage = (e: MessageEvent<{ pcm: ArrayBuffer; rms: number }>) => {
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
    setStatus("idle");
  }

  function sendText(text: string) {
    r.current.ws?.send(JSON.stringify({ type: "text", text }));
    addCaption({ role: "user", text, final: true });
  }

  return { status, captions, latencyMs, error, order, toolLog, start, stop, sendText };
}
