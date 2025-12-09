import { useQuery } from '@tanstack/react-query'
import { Key, Calendar, Shield } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { api } from '@/services/api'

export default function MyAccessPage() {
  const { data: accessData, isLoading } = useQuery({
    queryKey: ['my-access-by-app'],
    queryFn: () => api.getMyAccessByApplication(),
  })
  
  // Handle paginated responses
  const data = accessData?.results || accessData || []
  
  if (isLoading) {
    return <div className="flex items-center justify-center p-8">Loading...</div>
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">My Access</h2>
          <p className="text-muted-foreground">View your current access entitlements</p>
        </div>
        <Button asChild>
          <a href="/request-access">Request New Access</a>
        </Button>
      </div>
      
      {!Array.isArray(data) || data.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Key className="h-12 w-12 text-muted-foreground" />
            <h3 className="mt-4 text-lg font-medium">No Access Yet</h3>
            <p className="text-muted-foreground">Request access to applications to get started</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          {data?.map((appGroup: any) => (
            <Card key={appGroup.application.id}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-5 w-5" />
                  {appGroup.application.name}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {appGroup.entitlements.map((ent: any) => (
                    <div key={ent.id} className="flex items-center justify-between rounded-lg border p-4">
                      <div>
                        <p className="font-medium">{ent.entitlement.name}</p>
                        <p className="text-sm text-muted-foreground">{ent.entitlement.code}</p>
                        <div className="mt-1 flex gap-2">
                          {ent.entitlement.hex_actions.map((action: string) => (
                            <span key={action} className="rounded-full bg-blue-100 px-2 py-0.5 text-xs text-blue-800">
                              {action}
                            </span>
                          ))}
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="text-sm text-muted-foreground">
                          Granted: {new Date(ent.granted_at).toLocaleDateString()}
                        </p>
                        {ent.expires_at && (
                          <p className="flex items-center gap-1 text-sm text-orange-600">
                            <Calendar className="h-3 w-3" />
                            Expires: {new Date(ent.expires_at).toLocaleDateString()}
                          </p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
