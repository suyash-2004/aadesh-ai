import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import "./index.css";
import Demo from "./Demo";
import Manager from "./Manager";
import Ops from "./Ops";
import Rep from "./Rep";
import { Icon, Logo, type IconName } from "./ui";

const ROLES: { to: string; title: string; text: string; icon: IconName; cta: string }[] = [
  { to: "/rep", title: "Rep app", text: "Take orders by voice at the shop counter. Hindi, Tamil or English.", icon: "mic", cta: "Open on your phone" },
  { to: "/manager", title: "Manager console", text: "Approve credit, overdue and discount exceptions in one tap.", icon: "shield", cta: "Review approvals" },
  { to: "/ops", title: "Operations", text: "Watch every agent action live, with reply times and today's numbers.", icon: "dashboard", cta: "See activity" },
  { to: "/demo", title: "Demo layout", text: "Phone, activity and approvals side by side for the 1080p recording.", icon: "monitor", cta: "Open demo" },
];

function Home() {
  return (
    <main className="min-h-dvh bg-ink text-white">
      <div className="mx-auto flex max-w-5xl flex-col gap-10 px-5 py-12 md:py-20">
        <div className="flex flex-col gap-5">
          <Logo size={56} />
          <h1 className="max-w-2xl text-4xl font-extrabold leading-tight md:text-5xl">
            Speak the order. <span className="text-blue-400">Aadesh</span> does the rest.
          </h1>
          <p className="max-w-xl text-lg text-white/70">
            A voice agent for FMCG field reps: it finds the shop and products, checks stock, credit and offers,
            reads the order back and places it in the distributor system.
          </p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {ROLES.map((r) => (
            <Link key={r.to} to={r.to}
              className="group flex flex-col gap-3 rounded-2xl border border-white/10 bg-white/5 p-5 transition hover:border-white/25 hover:bg-white/10">
              <span className="grid h-12 w-12 place-items-center rounded-xl bg-brand text-white"><Icon name={r.icon} size={24} /></span>
              <span className="text-lg font-bold">{r.title}</span>
              <span className="text-sm text-white/65">{r.text}</span>
              <span className="mt-auto flex items-center gap-1 text-sm font-semibold text-blue-300">
                {r.cta}<Icon name="chevron" size={16} className="transition group-hover:translate-x-1" />
              </span>
            </Link>
          ))}
        </div>
        <p className="text-xs text-white/40">Build with Google Gemini · PS 02 · synthetic demo data</p>
      </div>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/rep" element={<Rep />} />
        <Route path="/manager" element={<Manager />} />
        <Route path="/ops" element={<Ops />} />
        <Route path="/demo" element={<Demo />} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>,
);
