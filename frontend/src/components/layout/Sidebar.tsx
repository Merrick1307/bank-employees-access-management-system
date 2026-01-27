import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Key,
  Users,
  ScrollText,
  Code,
  Settings,
} from 'lucide-react'
import { cn } from '@/utils/cn'
import { useAuthStore } from '@/stores/auth'

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'JWT Debugger', href: '/jwt-debugger', icon: Code },
  { name: 'Directory', href: '/directory', icon: Users },
  { name: 'Audit Logs', href: '/audit-logs', icon: ScrollText, requiresAuditor: true },
]

export default function Sidebar() {
  const { hasPermission } = useAuthStore()
  
  const filteredNav = navigation.filter(item => {
    if (item.requiresAuditor && !hasPermission('audit_logs', 'read')) return false
    return true
  })
  
  return (
    <div className="flex w-64 flex-col bg-slate-900">
      <div className="flex h-16 items-center justify-center border-b border-slate-800">
        <div className="text-center">
          <span className="text-xl font-bold text-white">BEAMS</span>
          <p className="text-xs text-slate-400">HEX IAM Showcase</p>
        </div>
      </div>
      
      <nav className="flex-1 space-y-1 px-3 py-4 overflow-y-auto">
        {filteredNav.map((item) => (
          <NavLink
            key={item.name}
            to={item.href}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-slate-800 text-white'
                  : 'text-slate-400 hover:bg-slate-800 hover:text-white'
              )
            }
          >
            <item.icon className="h-5 w-5" />
            {item.name}
          </NavLink>
        ))}
      </nav>
      
      <div className="border-t border-slate-800 p-3">
        <NavLink
          to="/sessions"
          className={({ isActive }) =>
            cn(
              'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
              isActive
                ? 'bg-slate-800 text-white'
                : 'text-slate-400 hover:bg-slate-800 hover:text-white'
            )
          }
        >
          <Settings className="h-5 w-5" />
          Sessions
        </NavLink>
      </div>
    </div>
  )
}
