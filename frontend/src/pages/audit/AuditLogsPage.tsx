import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { FileText, Search, Filter, Download, Calendar, User, Activity } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { api } from '@/services/api'

interface AuditLog {
  id: string
  timestamp: string
  action: string
  actor_email: string
  actor_id: string
  resource_type: string
  resource_id: string
  details: string
  ip_address: string
  user_agent: string
  status: 'success' | 'failure'
}

const ACTION_TYPES = [
  { value: '', label: 'All Actions' },
  { value: 'login', label: 'Login' },
  { value: 'logout', label: 'Logout' },
  { value: 'access_request', label: 'Access Request' },
  { value: 'access_grant', label: 'Access Grant' },
  { value: 'access_revoke', label: 'Access Revoke' },
  { value: 'approval', label: 'Approval' },
  { value: 'rejection', label: 'Rejection' },
  { value: 'certification', label: 'Certification' },
  { value: 'policy_change', label: 'Policy Change' },
  { value: 'user_create', label: 'User Create' },
  { value: 'user_update', label: 'User Update' },
  { value: 'role_assign', label: 'Role Assignment' },
]

export default function AuditLogsPage() {
  const [search, setSearch] = useState('')
  const [actionFilter, setActionFilter] = useState('')
  const [page, setPage] = useState(1)
  
  const { data: logsData, isLoading } = useQuery({
    queryKey: ['audit-logs', page, actionFilter, search],
    queryFn: () => api.getAuditLogs({
      page,
      action: actionFilter || undefined,
      actor: search || undefined,
    }),
  })
  
  const logs: AuditLog[] = logsData?.results || logsData || []
  const totalPages = logsData?.total_pages || 1
  
  const getActionBadgeVariant = (action: string) => {
    if (action.includes('login') || action.includes('logout')) return 'secondary'
    if (action.includes('grant') || action.includes('approve') || action.includes('certif')) return 'default'
    if (action.includes('revoke') || action.includes('reject') || action.includes('delete')) return 'destructive'
    return 'outline'
  }
  
  const formatTimestamp = (ts: string) => {
    const date = new Date(ts)
    return date.toLocaleString()
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Audit Logs</h2>
          <p className="text-muted-foreground">View and search system audit trail</p>
        </div>
        <Button variant="outline">
          <Download className="mr-2 h-4 w-4" />
          Export
        </Button>
      </div>
      
      <Card>
        <CardHeader>
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Search by actor email..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-10"
              />
            </div>
            <Select value={actionFilter} onValueChange={setActionFilter}>
              <SelectTrigger className="w-[200px]">
                <SelectValue placeholder="All Actions" />
              </SelectTrigger>
              <SelectContent>
                {ACTION_TYPES.map((type) => (
                  <SelectItem key={type.value} value={type.value}>{type.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
            </div>
          ) : logs.length === 0 ? (
            <div className="text-center py-8">
              <FileText className="mx-auto h-12 w-12 text-muted-foreground" />
              <h3 className="mt-2 text-sm font-semibold">No audit logs found</h3>
              <p className="mt-1 text-sm text-muted-foreground">
                Try adjusting your search or filter criteria.
              </p>
            </div>
          ) : (
            <div className="space-y-1">
              <div className="hidden md:grid grid-cols-12 gap-4 p-3 bg-muted/50 rounded-lg text-sm font-medium text-muted-foreground">
                <div className="col-span-2">Timestamp</div>
                <div className="col-span-2">Action</div>
                <div className="col-span-3">Actor</div>
                <div className="col-span-2">Resource</div>
                <div className="col-span-2">Details</div>
                <div className="col-span-1">Status</div>
              </div>
              
              {logs.map((log) => (
                <div
                  key={log.id}
                  className="grid grid-cols-1 md:grid-cols-12 gap-2 md:gap-4 p-3 hover:bg-muted/30 rounded-lg border-b last:border-0"
                >
                  <div className="md:col-span-2 flex items-center gap-2 text-sm">
                    <Calendar className="h-4 w-4 text-muted-foreground md:hidden" />
                    <span className="text-muted-foreground">{formatTimestamp(log.timestamp)}</span>
                  </div>
                  <div className="md:col-span-2">
                    <Badge variant={getActionBadgeVariant(log.action)} className="text-xs">
                      {log.action.replace(/_/g, ' ')}
                    </Badge>
                  </div>
                  <div className="md:col-span-3 flex items-center gap-2 text-sm">
                    <User className="h-4 w-4 text-muted-foreground md:hidden" />
                    <span className="truncate">{log.actor_email}</span>
                  </div>
                  <div className="md:col-span-2 text-sm text-muted-foreground">
                    <span className="truncate">{log.resource_type}</span>
                  </div>
                  <div className="md:col-span-2 text-sm text-muted-foreground truncate">
                    {log.details}
                  </div>
                  <div className="md:col-span-1">
                    <Badge variant={log.status === 'success' ? 'default' : 'destructive'} className="text-xs">
                      {log.status}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
          
          {totalPages > 1 && (
            <div className="flex justify-center gap-2 mt-6">
              <Button
                variant="outline"
                size="sm"
                disabled={page === 1}
                onClick={() => setPage(p => p - 1)}
              >
                Previous
              </Button>
              <span className="flex items-center px-3 text-sm text-muted-foreground">
                Page {page} of {totalPages}
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={page === totalPages}
                onClick={() => setPage(p => p + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
