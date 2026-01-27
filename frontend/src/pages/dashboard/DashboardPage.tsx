import { useNavigate } from 'react-router-dom'
import { Shield, Users, ScrollText, Code, ShieldCheck, ShieldX } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useAuthStore } from '@/stores/auth'

export default function DashboardPage() {
  const navigate = useNavigate()
  const { user, hasPermission } = useAuthStore()
  
  // Demo permission checks to showcase
  const canReadAuditLogs = hasPermission('audit_logs', 'read')
  const canManageEmployees = hasPermission('employees', 'manage')
  const canManagePolicies = hasPermission('policies', 'manage')
  
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">HEX IAM Showcase</h2>
        <p className="text-muted-foreground">Welcome, {user?.email}</p>
      </div>

      {/* User Info Card */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield className="h-5 w-5" />
            Your Identity
          </CardTitle>
          <CardDescription>
            Authenticated via HEX IAM OAuth 2.0 / OIDC
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-3">
            <div>
              <p className="text-sm text-muted-foreground">Email</p>
              <p className="font-medium">{user?.email}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Tenant ID</p>
              <p className="font-mono text-sm">{user?.tenantId}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Role</p>
              <Badge variant="secondary">{user?.role || 'user'}</Badge>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Permission Demo Cards */}
      <div>
        <h3 className="text-lg font-semibold mb-4">Permission-Gated Features</h3>
        <p className="text-sm text-muted-foreground mb-4">
          These cards demonstrate O(1) local permission checks using the embedded JWT policy.
          Your visibility depends on your HEX IAM permissions.
        </p>
        
        <div className="grid gap-4 md:grid-cols-3">
          <Card className={!canReadAuditLogs ? 'opacity-50' : ''}>
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <CardTitle className="text-base flex items-center gap-2">
                  <ScrollText className="h-4 w-4" />
                  Audit Logs
                </CardTitle>
                {canReadAuditLogs ? (
                  <ShieldCheck className="h-4 w-4 text-green-600" />
                ) : (
                  <ShieldX className="h-4 w-4 text-red-500" />
                )}
              </div>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground mb-3">
                Requires: <code className="text-xs bg-slate-100 px-1 rounded">audit_logs:read</code>
              </p>
              <Button 
                size="sm" 
                disabled={!canReadAuditLogs}
                onClick={() => navigate('/audit-logs')}
              >
                {canReadAuditLogs ? 'View Logs' : 'Access Denied'}
              </Button>
            </CardContent>
          </Card>

          <Card className={!canManageEmployees ? 'opacity-50' : ''}>
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <CardTitle className="text-base flex items-center gap-2">
                  <Users className="h-4 w-4" />
                  Employee Management
                </CardTitle>
                {canManageEmployees ? (
                  <ShieldCheck className="h-4 w-4 text-green-600" />
                ) : (
                  <ShieldX className="h-4 w-4 text-red-500" />
                )}
              </div>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground mb-3">
                Requires: <code className="text-xs bg-slate-100 px-1 rounded">employees:manage</code>
              </p>
              <Button 
                size="sm" 
                disabled={!canManageEmployees}
                onClick={() => navigate('/directory')}
              >
                {canManageEmployees ? 'Manage' : 'Access Denied'}
              </Button>
            </CardContent>
          </Card>

          <Card className={!canManagePolicies ? 'opacity-50' : ''}>
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <CardTitle className="text-base flex items-center gap-2">
                  <Shield className="h-4 w-4" />
                  Policy Administration
                </CardTitle>
                {canManagePolicies ? (
                  <ShieldCheck className="h-4 w-4 text-green-600" />
                ) : (
                  <ShieldX className="h-4 w-4 text-red-500" />
                )}
              </div>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground mb-3">
                Requires: <code className="text-xs bg-slate-100 px-1 rounded">policies:manage</code>
              </p>
              <Button size="sm" disabled={!canManagePolicies}>
                {canManagePolicies ? 'Manage Policies' : 'Access Denied'}
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Quick Links */}
      <Card>
        <CardHeader>
          <CardTitle>Explore HEX IAM Features</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 md:grid-cols-2">
            <Button variant="outline" className="justify-start" onClick={() => navigate('/jwt-debugger')}>
              <Code className="mr-2 h-4 w-4" />
              JWT Debugger - Inspect your token and test permissions
            </Button>
            <Button variant="outline" className="justify-start" onClick={() => navigate('/sessions')}>
              <Shield className="mr-2 h-4 w-4" />
              Sessions - Manage your active login sessions
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
