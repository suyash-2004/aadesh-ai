import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { Icon, Logo, type IconName } from "./ui";

const LINKS: { to: string; label: string; icon: IconName }[] = [
  { to: "/manager", label: "Approvals", icon: "shield" },
  { to: "/ops", label: "Operations", icon: "dashboard" },
  { to: "/rep", label: "Rep app", icon: "phone" },
  { to: "/demo", label: "Demo", icon: "monitor" },
];

// Top bar for the desktop consoles (manager, ops). compact = embedded in /demo: no nav.
export function ConsoleHeader({ title, sub, right, compact = false }: { title: string; sub?: string; right?: ReactNode; compact?: boolean }) {
  return (
    <header className={`flex flex-wrap items-center gap-3 ${compact ? "border-b border-line bg-white px-4 py-3" : "bg-ink px-5 py-3 text-white"}`}>
      {!compact && <NavLink to="/" aria-label="Home"><Logo size={34} /></NavLink>}
      <div className="min-w-0">
        <h1 className={`font-extrabold ${compact ? "text-base" : "text-lg"}`}>{title}</h1>
        {sub && <p className={`text-xs ${compact ? "text-muted" : "text-white/60"}`}>{sub}</p>}
      </div>
      {!compact && (
        <nav className="ml-4 hidden gap-1 md:flex" aria-label="Consoles">
          {LINKS.map((l) => (
            <NavLink key={l.to} to={l.to}
              className={({ isActive }) => `flex min-h-10 items-center gap-2 rounded-lg px-3 text-sm font-semibold transition ${isActive ? "bg-white/15 text-white" : "text-white/65 hover:bg-white/10 hover:text-white"}`}>
              <Icon name={l.icon} size={16} />{l.label}
            </NavLink>
          ))}
        </nav>
      )}
      <div className="ml-auto flex items-center gap-2">{right}</div>
    </header>
  );
}
