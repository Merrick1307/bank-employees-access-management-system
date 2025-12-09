import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Monitor, Smartphone, Globe, Trash2, LogOut } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { api } from '@/services/api'
import { useToast } from '@/hooks/use-toast'

export default function SessionsPage() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  
  const { data: sessions, isLoading } = useQuery({
    queryKey: ['sessions'],
    queryFn: () => api.getSessions(),
  })
  
  const revokeMutation = useMutation({
    mutationFn: (jti: string) => api.revokeSession(jti),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions'] })
      toast({ title: 'Session revoked' })
    },
  })
  
  const logoutAllMutation = useMutation({
    mutationFn: () => api.logoutAll(),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['sessions'] })
      toast({ title: `Logged out from ${data.revoked_count} sessions` })
    },
  })
  
  const getDeviceIcon = (userAgent: string) => {
    if (userAgent?.includes('Mobile')) return Smartphone
    return Monitor
  }
  
  if (isLoading) {
    return <div className="flex items-center justify-center p-8">Loading...</div>
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Active Sessions</h2>
          <p className="text-muted-foreground">Manage your active login sessions</p>
        </div>
        <Button
          variant="destructive"
          onClick={() => logoutAllMutation.mutate()}
          disabled={logoutAllMutation.isPending}
        >
          <LogOut className="mr-2 h-4 w-4" />
          Logout All Sessions
        </Button>
      </div>
      
      <Card>
        <CardHeader>
          <CardTitle>Your Sessions</CardTitle>
          <CardDescription>
            These are the devices currently logged into your account
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {sessions?.sessions?.map((session: any) => {
              const DeviceIcon = getDeviceIcon(session.device_info?.user_agent || '')
              const isCurrentSession = false // Would need to compare with current token
              
              return (
                <div key={session.jti} className="flex items-center justify-between rounded-lg border p-4">
                  <div className="flex items-center gap-4">
                    <div className="rounded-full bg-gray-100 p-2">
                      <DeviceIcon className="h-5 w-5 text-gray-600" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <p className="font-medium">
                          {session.device_info?.user_agent?.split(' ')[0] || 'Unknown Device'}
                        </p>
                        {isCurrentSession && (
                          <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs text-green-800">
                            Current
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-2 text-sm text-muted-foreground">
                        <Globe className="h-3 w-3" />
                        <span>{session.ip_address || 'Unknown IP'}</span>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Created: {new Date(session.created_at).toLocaleString()}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Expires: {new Date(session.expires_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                  
                  {!isCurrentSession && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => revokeMutation.mutate(session.jti)}
                      disabled={revokeMutation.isPending}
                    >
                      <Trash2 className="h-4 w-4 text-red-500" />
                    </Button>
                  )}
                </div>
              )
            })}
            
            {(!sessions?.sessions || sessions.sessions.length === 0) && (
              <p className="text-center text-muted-foreground py-8">
                No active sessions found
              </p>
            )}
          </div>
        </CardContent>
      </Card>
      
      <Card>
        <CardHeader>
          <CardTitle>Security Tips</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-muted-foreground">
          <p>• Review your active sessions regularly</p>
          <p>• Revoke sessions from devices you don't recognize</p>
          <p>• Use "Logout All Sessions" if you suspect unauthorized access</p>
          <p>• Sessions expire automatically after the configured timeout</p>
        </CardContent>
      </Card>
    </div>
  )
}
