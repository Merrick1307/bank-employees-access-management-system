import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Key,
  FileText,
  CheckSquare,
  ClipboardCheck,
  Box,
  Shield,
  Settings,
  AlertTriangle,
  Users,
  Building2,
  UserPlus,
  ScrollText,
} from 'lucide-react'
import { cn } from '@/utils/cn'
import { useAuthStore } from '@/stores/auth'

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'My Access', href: '/my-access', icon: Key },
  { name: 'Request Access', href: '/request-access', icon: FileText },
  { name: 'My Requests', href: '/my-requests', icon: FileText },
  { name: 'Pending Approvals', href: '/pending-approvals', icon: CheckSquare, requiresApproval: true },
  { name: 'Certifications', href: '/certifications', icon: ClipboardCheck, requiresCertify: true },
  { name: 'Resources', href: '/resources', icon: Box },
]

const directoryNavigation = [
  { name: 'Directory', href: '/directory', icon: Users },
  { name: 'Org Chart', href: '/directory/org-chart', icon: Building2 },
  { name: 'Invite', href: '/directory/invite', icon: UserPlus, requiresManager: true },
]

const complianceNavigation = [
  { name: 'Audit Logs', href: '/audit-logs', icon: ScrollText, requiresAuditor: true },
  { name: 'SoD Policies', href: '/compliance/sod-policies', icon: Shield, requiresAuditor: true },
  { name: 'SoD Violations', href: '/compliance/sod-violations', icon: AlertTriangle, requiresAuditor: true },
]

export default function Sidebar() {
  const { hasPermission } = useAuthStore()
  
  const filteredNav = navigation.filter(item => {
    if (item.requiresApproval && !hasPermission('access_requests', 'approve')) return false
    if (item.requiresCertify && !hasPermission('certifications', 'approve')) return false
    if (item.requiresCompliance && !hasPermission('audit_logs', 'read')) return false
    return true
  })
  
  return (
    <div className="flex w-64 flex-col bg-slate-900">
      <div className="flex h-16 items-center justify-center border-b border-slate-800">
        <span className="text-xl font-bold text-white">BEAMS</span>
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
        
        <div className="pt-4 pb-2">
          <p className="px-3 text-xs font-semibold text-slate-500 uppercase tracking-wider">
            Directory
          </p>
        </div>
        {directoryNavigation.filter(item => {
          if (item.requiresManager && !hasPermission('employees', 'manage')) return false
          return true
        }).map((item) => (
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
        
        {hasPermission('audit_logs', 'read') && (
          <>
            <div className="pt-4 pb-2">
              <p className="px-3 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                Compliance
              </p>
            </div>
            {complianceNavigation.map((item) => (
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
          </>
        )}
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
