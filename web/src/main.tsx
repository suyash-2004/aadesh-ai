import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import { useVoiceSession } from "./useVoiceSession";

// Phase 3 voice test page. Routes /rep /manager /ops /demo come in Phase 6.
function VoiceTest() {
  const { status, captions, latencyMs, error, start, stop, sendText } = useVoiceSession();
  const [text, setText] = useState("");
  const on = status !== "idle";
  const badge = latencyMs === null ? "bg-gray-300" : latencyMs < 1000 ? "bg-green-500" : latencyMs < 2000 ? "bg-amber-500" : "bg-red-500";

  return (
    <main className="mx-auto flex h-dvh max-w-md flex-col gap-3 p-4">
      <header className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">Aadesh AI</h1>
        <span className="text-sm text-gray-500">{status}</span>
        <span className={`rounded-full px-3 py-1 text-sm text-white ${badge}`}>
          {latencyMs === null ? "–" : `${(latencyMs / 1000).toFixed(1)} s`}
        </span>
      </header>

      {error && <p role="alert" className="rounded-lg bg-amber-100 px-3 py-2 text-sm text-amber-900">{error}</p>}

      <section className="flex flex-1 flex-col gap-2 overflow-y-auto">
        {captions.map((c, i) => (
          <p key={i} className={`max-w-[80%] rounded-2xl px-3 py-2 ${c.role === "user" ? "self-end bg-blue-600 text-white" : "self-start bg-gray-100"} ${c.final ? "" : "opacity-60"}`}>
            {c.text}
          </p>
        ))}
      </section>

      <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (text && on) { sendText(text); setText(""); } }}>
        <input className="flex-1 rounded-lg border px-3 py-2" placeholder="Type instead…" value={text} onChange={(e) => setText(e.target.value)} disabled={!on} />
      </form>

      <button
        onClick={on ? stop : start}
        className={`h-20 rounded-full text-lg font-semibold text-white ${on ? "animate-pulse bg-red-600" : "bg-blue-600"}`}
        aria-label={on ? "Stop listening" : "Start listening"}
      >
        {on ? "Stop" : "Tap to talk"}
      </button>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <VoiceTest />
  </StrictMode>,
);
