import { useEffect, useState } from "react";

// Screens poll the DMS through the voice server's /api (browser never talks to the DMS directly).
// ponytail: 1 s polling; Firestore listeners if many screens or a multi-instance DMS ever need it.
export function usePoll<T>(path: string | null, ms = 1000): T | null {
  const [data, setData] = useState<T | null>(null);
  useEffect(() => {
    if (!path) return;
    let alive = true;
    const tick = () =>
      fetch(`/api/${path}`)
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => alive && d !== null && setData(d))
        .catch(() => {});
    tick();
    const id = setInterval(tick, ms);
    return () => { alive = false; clearInterval(id); };
  }, [path, ms]);
  return data;
}

export const post = (path: string, body: unknown) =>
  fetch(`/api/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
    .then((r) => r.json());

export const rupees = (n: number | null | undefined) => (n == null ? "–" : `₹${n.toLocaleString("en-IN")}`);
