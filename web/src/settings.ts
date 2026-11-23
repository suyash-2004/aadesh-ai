import { useState } from "react";

// Per-phone rep settings, kept in localStorage (wrapped: private mode or blocked storage falls back to defaults).
export const VOICES = [
  { id: "Kore", desc: "Firm, clear" },
  { id: "Aoede", desc: "Light, breezy" },
  { id: "Leda", desc: "Young, friendly" },
  { id: "Puck", desc: "Upbeat" },
  { id: "Charon", desc: "Calm, informative" },
] as const;

export type Settings = { voice: string; ptt: boolean; ns: boolean };
const KEY = "aadesh.settings";
const DEFAULTS: Settings = { voice: "Kore", ptt: false, ns: true };

function load(): Settings {
  try {
    const old = localStorage.getItem("aadesh.ptt"); // earlier builds stored only this
    const s = JSON.parse(localStorage.getItem(KEY) ?? "{}");
    return { ...DEFAULTS, ...(old !== null ? { ptt: old === "1" } : {}), ...s };
  } catch { return DEFAULTS; }
}

export function useSettings() {
  const [s, set] = useState<Settings>(load);
  function update(patch: Partial<Settings>) {
    const next = { ...s, ...patch };
    set(next);
    try { localStorage.setItem(KEY, JSON.stringify(next)); } catch { /* this page only */ }
  }
  return [s, update] as const;
}
