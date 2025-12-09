import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { AppWindow, Shield, AlertTriangle, Plus } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const riskColors: Record<string, string> = {
  low: 'bg-green-100 text-green-800',
  medium: 'bg-yellow-100 text-yellow-800',
  high: 'bg-orange-100 text-orange-800',
  critical: 'bg-red-100 text-red-800',
}

export default function ApplicationsPage() {
  const { hasPermission } = useAuthStore()
  
  const { data: applicationsData, isLoading } = useQuery({
    queryKey: ['applications'],
    queryFn: () => api.getApplications(),
  })
  
  // Handle paginated responses
  const applications = applicationsData?.results || applicationsData || []
  
  if (isLoading) {
    return <div className="flex items-center justify-center p-8">Loading...</div>
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Applications</h2>
          <p className="text-muted-foreground">Browse available applications and their access options</p>
        </div>
        {hasPermission('applications', 'write') && (
          <Button asChild>
            <Link to="/applications/onboard">
              <Plus className="h-4 w-4 mr-2" /> Onboard Application
            </Link>
          </Button>
        )}
      </div>
      
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {Array.isArray(applications) && applications.map((app: any) => (
          <Card key={app.id} className="hover:shadow-md transition-shadow">
            <CardHeader>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="rounded-lg bg-primary/10 p-2">
                    <AppWindow className="h-6 w-6 text-primary" />
                  </div>
                  <div>
                    <CardTitle className="text-lg">{app.name}</CardTitle>
                    <p className="text-sm text-muted-foreground">{app.code}</p>
                  </div>
                </div>
                <span className={`rounded-full px-2 py-1 text-xs ${riskColors[app.risk_level]}`}>
                  {app.risk_level}
                </span>
              </div>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground line-clamp-2">
                {app.description || 'No description available'}
              </p>
              
              <div className="mt-4 flex items-center gap-4 text-sm">
                <div className="flex items-center gap-1">
                  <Shield className="h-4 w-4 text-muted-foreground" />
                  <span>{app.entitlement_count} entitlements</span>
                </div>
                
                {app.is_sox_relevant && (
                  <span className="rounded bg-purple-100 px-1.5 py-0.5 text-xs text-purple-800">
                    SOX
                  </span>
                )}
                {app.is_pci_relevant && (
                  <span className="rounded bg-blue-100 px-1.5 py-0.5 text-xs text-blue-800">
                    PCI
                  </span>
                )}
              </div>
              
              <div className="mt-4">
                <p className="text-xs text-muted-foreground">
                  Owner: {app.business_owner_email || 'Not assigned'}
                </p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
