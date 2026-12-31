import { BriefcaseBusiness, History, LayoutDashboard, Plus, UserRound, X } from "lucide-react";
import { NavLink } from "react-router-dom";

interface SidebarProps {
  mobileOpen: boolean;
  onMobileClose: () => void;
}

const navigation = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/apply/new", label: "New Application", icon: Plus },
  { to: "/history", label: "History", icon: History },
  { to: "/profile", label: "Profile", icon: UserRound }
];

export default function Sidebar({ mobileOpen, onMobileClose }: SidebarProps) {
  return (
    <aside
      className={`fixed inset-y-0 left-0 z-50 w-64 border-r border-white/10 bg-ink-950 px-4 py-5 text-white transition-transform duration-200 lg:translate-x-0 ${
        mobileOpen ? "translate-x-0" : "-translate-x-full"
      }`}
      aria-label="Primary navigation"
    >
      <div className="mb-8 flex h-12 items-center justify-between px-2">
        <NavLink
          to="/"
          className="flex items-center gap-3 rounded-xl focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-mint-200"
          onClick={onMobileClose}
          aria-label="AI Job Applier dashboard"
        >
          <span className="grid h-10 w-10 place-items-center rounded-2xl bg-mint-200 text-ink-950 shadow-lg shadow-mint-400/20">
            <BriefcaseBusiness size={20} aria-hidden="true" />
          </span>
          <span>
            <span className="block text-sm font-bold leading-tight">AI Job Applier</span>
            <span className="mt-1 block text-[11px] text-slate-400">Application workspace</span>
          </span>
        </NavLink>
        <button
          type="button"
          className="rounded-lg p-2 text-slate-300 transition hover:bg-white/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-mint-200 lg:hidden"
          onClick={onMobileClose}
          aria-label="Close navigation"
        >
          <X size={20} aria-hidden="true" />
        </button>
      </div>
      <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">
        Workspace
      </p>
      <nav className="space-y-1.5" aria-label="Workspace">
        {navigation.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={onMobileClose}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-2xl px-3 py-3 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-mint-200 ${
                isActive
                  ? "bg-mint-200 text-ink-950 shadow-lg shadow-black/10"
                  : "text-slate-300 hover:bg-white/[0.08] hover:text-white"
              }`
            }
          >
            <Icon size={18} strokeWidth={1.9} aria-hidden="true" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="absolute bottom-5 left-4 right-4 rounded-2xl border border-white/10 bg-gradient-to-br from-ink-800 to-ink-950 p-4">
        <div className="flex items-center gap-2 text-mint-200">
          <span className="h-1.5 w-1.5 rounded-full bg-mint-300" aria-hidden="true" />
          <span className="text-[10px] font-bold uppercase tracking-[0.16em]">Thoughtful by design</span>
        </div>
        <p className="mt-3 text-sm font-semibold text-white">Stay in control.</p>
        <p className="mt-1.5 text-xs leading-5 text-slate-400">
          Every application is yours to review before it goes anywhere.
        </p>
      </div>
    </aside>
  );
}
