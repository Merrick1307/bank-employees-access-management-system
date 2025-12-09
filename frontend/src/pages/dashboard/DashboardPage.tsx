import { useQuery } from '@tanstack/react-query'
import { Key, FileText, CheckSquare, AlertTriangle } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

export default function DashboardPage() {
  const { user, hasPermission } = useAuthStore()
  
  const { data: myAccessData } = useQuery({
    queryKey: ['my-access'],
    queryFn: () => api.getMyAccess(),
  })
  
  const { data: myRequestsData } = useQuery({
    queryKey: ['my-requests'],
    queryFn: () => api.getMyRequests(),
  })
  
  const { data: pendingApprovalsData } = useQuery({
    queryKey: ['pending-approvals'],
    queryFn: () => api.getPendingApprovals(),
    enabled: hasPermission('access_requests', 'approve'),
  })
  
  const { data: certificationsData } = useQuery({
    queryKey: ['certifications'],
    queryFn: () => api.getMyCertificationItems(),
    enabled: hasPermission('certifications', 'approve'),
  })
  
  // Handle paginated responses (results array) or direct arrays
  const myAccess = myAccessData?.results || myAccessData || []
  const myRequests = myRequestsData?.results || myRequestsData || []
  const pendingApprovals = pendingApprovalsData?.results || pendingApprovalsData || []
  const certifications = certificationsData?.results || certificationsData || []
  
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Dashboard</h2>
        <p className="text-muted-foreground">Welcome back, {user?.email}</p>
      </div>
      
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">My Entitlements</CardTitle>
            <Key className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{Array.isArray(myAccess) ? myAccess.length : 0}</div>
            <p className="text-xs text-muted-foreground">Active access rights</p>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">My Requests</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {Array.isArray(myRequests) ? myRequests.filter((r: any) => r.status === 'pending').length : 0}
            </div>
            <p className="text-xs text-muted-foreground">Pending requests</p>
          </CardContent>
        </Card>
        
        {hasPermission('access_requests', 'approve') && (
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Pending Approvals</CardTitle>
              <CheckSquare className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{Array.isArray(pendingApprovals) ? pendingApprovals.length : 0}</div>
              <p className="text-xs text-muted-foreground">Awaiting your action</p>
            </CardContent>
          </Card>
        )}
        
        {hasPermission('certifications', 'approve') && (
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Certifications</CardTitle>
              <AlertTriangle className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{Array.isArray(certifications) ? certifications.length : 0}</div>
              <p className="text-xs text-muted-foreground">Pending reviews</p>
            </CardContent>
          </Card>
        )}
      </div>
      
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recent Activity</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {Array.isArray(myRequests) && myRequests.length > 0 ? (
                myRequests.slice(0, 5).map((request: any) => (
                  <div key={request.id} className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium">{request.request_number}</p>
                      <p className="text-xs text-muted-foreground">{request.application_name}</p>
                    </div>
                    <span className={`rounded-full px-2 py-1 text-xs ${
                      request.status === 'approved' ? 'bg-green-100 text-green-800' :
                      request.status === 'pending' ? 'bg-yellow-100 text-yellow-800' :
                      request.status === 'rejected' ? 'bg-red-100 text-red-800' :
                      'bg-gray-100 text-gray-800'
                    }`}>
                      {request.status_display}
                    </span>
                  </div>
                ))
              ) : (
                <p className="text-sm text-muted-foreground">No recent activity</p>
              )}
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader>
            <CardTitle>My Access by Application</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {Array.isArray(myAccess) && myAccess.length > 0 ? (
                myAccess.slice(0, 5).map((ent: any) => (
                  <div key={ent.id} className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium">{ent.entitlement?.name || ent.name}</p>
                      <p className="text-xs text-muted-foreground">{ent.entitlement?.application_name || ent.application_name}</p>
                    </div>
                    {ent.expires_at && (
                      <span className="text-xs text-muted-foreground">
                        Expires: {new Date(ent.expires_at).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                ))
              ) : (
                <p className="text-sm text-muted-foreground">No access yet</p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
