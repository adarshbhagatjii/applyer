import { BriefcaseBusiness, Compass, History, LayoutDashboard, LogOut, Plus, Settings as SettingsIcon, UserRound, X } from 'lucide-react'
import PropTypes from 'prop-types'
import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/auth-context'

const navigation = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/explore', label: 'Explore', icon: Compass },
  { to: '/apply/new', label: 'New Application', icon: Plus },
  { to: '/history', label: 'History', icon: History },
  { to: '/profile', label: 'Profile', icon: UserRound },
  { to: '/settings', label: 'Settings', icon: SettingsIcon },
]

export default function Sidebar({ mobileOpen, onMobileClose }) {
  const { signOut, user } = useAuth()
  const navigate = useNavigate()
  return (
    <aside
      className={`fixed inset-y-0 left-0 z-50 w-64 border-r border-white/10 bg-ink-950 px-4 py-5 text-white transition-transform duration-200 lg:translate-x-0 ${
        mobileOpen ? 'translate-x-0' : '-translate-x-full'
      }`}
      aria-label="Primary navigation"
    >
      <div className="mb-8 flex h-12 items-center justify-between px-2">
        <NavLink to="/" className="flex items-center gap-3" onClick={onMobileClose}>
          <span className="grid h-10 w-10 place-items-center rounded-2xl bg-mint-300 text-ink-950 shadow-lg shadow-mint-400/20">
            <BriefcaseBusiness size={20} aria-hidden="true" />
          </span>
          <div>
            <p className="text-sm font-bold leading-tight">AI Job Applier</p>
            <p className="text-[11px] text-slate-400">Application copilot</p>
          </div>
        </NavLink>
        <button
          type="button"
          className="rounded-lg p-2 text-slate-300 hover:bg-white/10 lg:hidden"
          onClick={onMobileClose}
          aria-label="Close navigation"
        >
          <X size={20} />
        </button>
      </div>

      <nav className="space-y-1.5">
        {navigation.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={onMobileClose}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-2xl px-3 py-3 text-sm font-semibold transition ${
                isActive
                  ? 'bg-mint-300 text-ink-950 shadow-lg shadow-black/10'
                  : 'text-slate-300 hover:bg-white/8 hover:text-white'
              }`
            }
          >
            <Icon size={18} aria-hidden="true" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="absolute bottom-5 left-4 right-4">
        <button
          type="button"
          onClick={() => {
            signOut()
            navigate('/login', { replace: true })
            onMobileClose()
          }}
          className="flex w-full items-center gap-3 rounded-2xl px-3 py-3 text-sm font-semibold text-slate-300 transition hover:bg-white/10 hover:text-white"
        >
          <LogOut size={18} />
          Sign out
        </button>
        {user?.email && <p className="mt-2 truncate px-3 text-xs text-slate-500">{user.email}</p>}
      </div>
    </aside>
  )
}

Sidebar.propTypes = {
  mobileOpen: PropTypes.bool.isRequired,
  onMobileClose: PropTypes.func.isRequired,
}
