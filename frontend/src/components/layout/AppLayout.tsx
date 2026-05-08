import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuthStore } from '@/hooks/useAuth'
import {
  LayoutDashboard, FileText, MessageSquare, LogOut,
  Brain, ChevronRight, User, Shield
} from 'lucide-react'
import clsx from 'clsx'

const navItems = [
  { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Documents', path: '/documents', icon: FileText },
  { label: 'Ask AI', path: '/chat', icon: MessageSquare },
]

export default function AppLayout() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  return (
    <div className="flex h-screen bg-gray-50 overflow-hidden">
      {/* ─── Sidebar ──────────────────────────────────────────────── */}
      <aside className="w-60 flex-shrink-0 bg-white border-r border-gray-100 shadow-sidebar flex flex-col">
        {/* Logo */}
        <div className="px-5 py-5 border-b border-gray-100">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-navy-600 rounded-lg flex items-center justify-center flex-shrink-0">
              <Brain className="w-4.5 h-4.5 text-white" size={18} />
            </div>
            <div>
              <p className="text-sm font-bold text-navy-700 leading-tight">DocIntelligence</p>
              <p className="text-[10px] text-gray-400 font-medium tracking-wide uppercase">RAG Platform</p>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-3 py-4 space-y-0.5">
          <p className="text-[10px] font-semibold text-gray-400 uppercase tracking-wider px-3 mb-2">Menu</p>
          {navItems.map(({ label, path, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              className={({ isActive }) =>
                clsx(
                  'sidebar-item',
                  isActive && 'sidebar-item-active'
                )
              }
            >
              {({ isActive }) => (
                <>
                  <Icon size={16} className={clsx(isActive ? 'text-navy-600' : 'text-gray-400')} />
                  <span>{label}</span>
                  {isActive && <ChevronRight size={14} className="ml-auto text-navy-400" />}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        {/* User footer */}
        <div className="px-3 py-4 border-t border-gray-100">
          <div className="flex items-center gap-2.5 px-3 py-2.5 rounded-lg bg-gray-50 mb-1">
            <div className="w-7 h-7 rounded-full bg-navy-100 flex items-center justify-center flex-shrink-0">
              <User size={13} className="text-navy-600" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-semibold text-gray-800 truncate">{user?.full_name}</p>
              <p className="text-[10px] text-gray-400 truncate">{user?.email}</p>
            </div>
            <span className={clsx(
              'badge text-[9px]',
              user?.role === 'admin' ? 'bg-navy-100 text-navy-700' : 'bg-gray-100 text-gray-500'
            )}>
              {user?.role}
            </span>
          </div>
          <button
            onClick={logout}
            className="sidebar-item w-full text-red-500 hover:bg-red-50 hover:text-red-600"
          >
            <LogOut size={15} />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      {/* ─── Main Content ─────────────────────────────────────────── */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}
