import { useQuery } from '@tanstack/react-query'
import { Shield, AlertTriangle, CheckCircle, Clock } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { api } from '@/services/api'

export default function ComplianceDashboardPage() {
  const { data: dashboard, isLoading } = useQuery({
    queryKey: ['compliance-dashboard'],
    queryFn: () => api.getComplianceDashboard(),
  })
  
  if (isLoading) {
    return <div className="flex items-center justify-center p-8">Loading...</div>
  }
  
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Compliance Dashboard</h2>
        <p className="text-muted-foreground">Monitor SoD violations and certification status</p>
      </div>
      
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">SoD Rules</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dashboard?.total_sod_rules || 0}</div>
            <p className="text-xs text-muted-foreground">Active rules</p>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Violations</CardTitle>
            <AlertTriangle className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">{dashboard?.active_violations || 0}</div>
            <p className="text-xs text-muted-foreground">Requiring attention</p>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Pending Certifications</CardTitle>
            <Clock className="h-4 w-4 text-yellow-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dashboard?.pending_certifications || 0}</div>
            <p className="text-xs text-muted-foreground">
              {dashboard?.overdue_certifications || 0} overdue
            </p>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Risk Accepted</CardTitle>
            <CheckCircle className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dashboard?.risk_accepted_violations || 0}</div>
            <p className="text-xs text-muted-foreground">With active waivers</p>
          </CardContent>
        </Card>
      </div>
      
      <Card>
        <CardHeader>
          <CardTitle>Recent SoD Violations</CardTitle>
        </CardHeader>
        <CardContent>
          {dashboard?.recent_violations?.length === 0 ? (
            <div className="flex items-center justify-center py-8 text-muted-foreground">
              <CheckCircle className="mr-2 h-5 w-5 text-green-500" />
              No active violations
            </div>
          ) : (
            <div className="space-y-4">
              {dashboard?.recent_violations?.map((violation: any) => (
                <div key={violation.id} className="flex items-center justify-between rounded-lg border p-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className={`rounded-full px-2 py-1 text-xs ${
                        violation.rule_severity === 'critical' ? 'bg-red-100 text-red-800' :
                        violation.rule_severity === 'high' ? 'bg-orange-100 text-orange-800' :
                        'bg-yellow-100 text-yellow-800'
                      }`}>
                        {violation.rule_severity}
                      </span>
                      <span className="font-medium">{violation.rule_code}</span>
                    </div>
                    <p className="text-sm text-muted-foreground">{violation.rule_name}</p>
                    <p className="text-sm">{violation.employee_email}</p>
                  </div>
                  <div className="text-right">
                    <span className={`rounded-full px-2 py-1 text-xs ${
                      violation.status === 'open' ? 'bg-red-100 text-red-800' :
                      violation.status === 'accepted' ? 'bg-orange-100 text-orange-800' :
                      'bg-green-100 text-green-800'
                    }`}>
                      {violation.status_display}
                    </span>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {new Date(violation.detected_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
