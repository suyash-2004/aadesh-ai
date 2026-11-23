import Manager from "./Manager";
import Ops from "./Ops";
import { Logo } from "./ui";

// Recording layout (Phase 10): phone on the left, agent activity over the manager console on the right. 1920x1080.
export default function Demo() {
  return (
    <main className="grid h-dvh grid-cols-[480px_1fr] gap-6 bg-gradient-to-br from-slate-900 via-slate-900 to-indigo-950 p-6">
      <div className="flex flex-col items-center justify-center gap-4">
        <div className="flex items-center gap-3 text-white">
          <Logo size={40} />
          <div>
            <p className="text-lg font-extrabold leading-tight">Aadesh AI</p>
            <p className="text-xs text-white/60">Voice orders for field sales · Gemini Live</p>
          </div>
        </div>
        <iframe src={`/rep?rep=${new URLSearchParams(location.search).get("rep") ?? "rep2"}`} title="Rep app" allow="microphone; autoplay"
          className="h-[860px] w-[400px] rounded-[2.75rem] border-[12px] border-black bg-white shadow-[0_30px_80px_rgb(0_0_0/0.5)] ring-1 ring-white/10" />
      </div>
      <div className="grid min-h-0 grid-rows-[1fr_1fr] gap-5">
        <section className="min-h-0 overflow-hidden rounded-3xl bg-canvas shadow-2xl"><Ops compact /></section>
        <section className="min-h-0 overflow-hidden rounded-3xl bg-canvas shadow-2xl"><Manager compact /></section>
      </div>
    </main>
  );
}
