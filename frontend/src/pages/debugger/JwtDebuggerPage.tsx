import { useState } from 'react'
import { Copy, Check, ShieldCheck, ShieldX, Code, Key, Loader2, Wifi, Zap } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { useAuthStore } from '@/stores/auth'
import { useToast } from '@/hooks/use-toast'
import { api } from '@/services/api'

const ACTION_VALUES: Record<string, number> = {
  read: 1,
  write: 2,
  delete: 4,
  approve: 8,
  manage: 16,
  export: 32,
}

function decodeJwt(token: string) {
  try {
    const parts = token.split('.')
    if (parts.length !== 3) throw new Error('Invalid JWT format')
    const payload = JSON.parse(atob(parts[1]))
    return payload
  } catch {
    return null
  }
}

function formatTimestamp(ts: number) {
  return new Date(ts * 1000).toLocaleString()
}

export default function JwtDebuggerPage() {
  const { accessToken, user, hasPermission } = useAuthStore()
  const { toast } = useToast()
  const [copied, setCopied] = useState(false)
  const [testResource, setTestResource] = useState('')
  const [testAction, setTestAction] = useState('read')
  const [testMode, setTestMode] = useState<'local' | 'live'>('local')
  const [testResult, setTestResult] = useState<{allowed: boolean; method: string} | null>(null)
  const [isTestLoading, setIsTestLoading] = useState(false)

  const payload = accessToken ? decodeJwt(accessToken) : null

  const copyToken = () => {
    if (accessToken) {
      navigator.clipboard.writeText(accessToken)
      setCopied(true)
      toast({ title: 'Token copied to clipboard' })
      setTimeout(() => setCopied(false), 2000)
    }
  }

  const testPermission = async () => {
    if (!testResource) {
      toast({ title: 'Enter a resource name', variant: 'destructive' })
      return
    }
    
    setIsTestLoading(true)
    try {
      if (testMode === 'local') {
        // Client-side O(1) check
        const allowed = hasPermission(testResource, testAction)
        setTestResult({ allowed, method: 'local (O(1) client-side)' })
      } else {
        // Server-side check via HEX IAM API
        const result = await api.testAuthorization(testResource, testAction, 'live')
        setTestResult({ 
          allowed: result.allowed, 
          method: `live (HEX IAM /authorize/authorize)` 
        })
      }
    } catch (error: any) {
      toast({ 
        title: 'Authorization test failed', 
        description: error.response?.data?.error || 'Could not complete test',
        variant: 'destructive' 
      })
      setTestResult(null)
    } finally {
      setIsTestLoading(false)
    }
  }

  const getPermissionActions = (value: number): string[] => {
    const actions: string[] = []
    for (const [action, bit] of Object.entries(ACTION_VALUES)) {
      if ((value & bit) === bit) {
        actions.push(action)
      }
    }
    return actions
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">JWT Debugger</h2>
        <p className="text-muted-foreground">
          Inspect your HEX IAM JWT token and test permissions
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Token Info */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Key className="h-5 w-5" />
              Access Token
            </CardTitle>
            <CardDescription>Your current JWT from HEX IAM</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-2">
              <code className="flex-1 rounded bg-slate-100 p-3 text-xs break-all max-h-24 overflow-auto">
                {accessToken ? `${accessToken.substring(0, 50)}...` : 'No token'}
              </code>
              <Button variant="outline" size="icon" onClick={copyToken}>
                {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
              </Button>
            </div>

            {payload && (
              <div className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Issuer (iss)</span>
                  <span className="font-mono text-xs">{payload.iss || 'N/A'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Audience (aud)</span>
                  <span className="font-mono text-xs">{payload.aud || 'N/A'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Subject (sub)</span>
                  <span>{payload.sub}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">User ID</span>
                  <span className="font-mono text-xs">{payload.user_id}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Tenant ID</span>
                  <span className="font-mono text-xs">{payload.tenant_id}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Role</span>
                  <Badge variant="secondary">{payload.role || 'user'}</Badge>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Issued At (iat)</span>
                  <span>{payload.iat ? formatTimestamp(payload.iat) : 'N/A'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Expires At (exp)</span>
                  <span>{payload.exp ? formatTimestamp(payload.exp) : 'N/A'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Token ID (jti)</span>
                  <span className="font-mono text-xs">{payload.jti || 'N/A'}</span>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Permission Tester */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5" />
              Permission Tester
            </CardTitle>
            <CardDescription>
              Test authorization using local (O(1)) or live (API call) modes
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Mode Toggle */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Authorization Mode</label>
              <div className="grid grid-cols-2 gap-2">
                <Button
                  variant={testMode === 'local' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setTestMode('local')}
                  className="justify-start"
                >
                  <Zap className="mr-2 h-4 w-4" />
                  Local (O(1))
                </Button>
                <Button
                  variant={testMode === 'live' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setTestMode('live')}
                  className="justify-start"
                >
                  <Wifi className="mr-2 h-4 w-4" />
                  Live (API)
                </Button>
              </div>
              <p className="text-xs text-muted-foreground">
                {testMode === 'local' 
                  ? 'Uses embedded JWT policy - instant, no network call' 
                  : 'Calls HEX IAM /authorize/authorize - real-time, revocation-aware'}
              </p>
            </div>
            
            <div className="space-y-2">
              <label className="text-sm font-medium">Resource</label>
              <Input
                placeholder="e.g., employees, audit_logs, policies"
                value={testResource}
                onChange={(e) => setTestResource(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Action</label>
              <select
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                value={testAction}
                onChange={(e) => setTestAction(e.target.value)}
              >
                {Object.keys(ACTION_VALUES).map((action) => (
                  <option key={action} value={action}>
                    {action} (bit: {ACTION_VALUES[action]})
                  </option>
                ))}
              </select>
            </div>
            <Button onClick={testPermission} className="w-full" disabled={isTestLoading}>
              {isTestLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Test Permission
            </Button>

            {testResult !== null && (
              <div
                className={`rounded-lg p-4 ${
                  testResult.allowed
                    ? 'bg-green-50 text-green-800'
                    : 'bg-red-50 text-red-800'
                }`}
              >
                <div className="flex items-center gap-2">
                  {testResult.allowed ? (
                    <ShieldCheck className="h-5 w-5" />
                  ) : (
                    <ShieldX className="h-5 w-5" />
                  )}
                  <span className="font-medium">
                    {testResult.allowed ? 'Permission Granted' : 'Permission Denied'}
                  </span>
                </div>
                <p className="text-xs mt-1 opacity-75">
                  Method: {testResult.method}
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Embedded Policy */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Code className="h-5 w-5" />
            Embedded Policy (Bitwise Permissions)
          </CardTitle>
          <CardDescription>
            HEX IAM embeds permissions directly in the JWT for O(1) authorization checks.
            Each resource has a numeric value where bits represent actions.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {user?.permissions && Object.keys(user.permissions).length > 0 ? (
            <div className="space-y-4">
              <div className="grid gap-3">
                {Object.entries(user.permissions).map(([resource, value]) => (
                  <div
                    key={resource}
                    className="flex items-center justify-between rounded-lg border p-4"
                  >
                    <div>
                      <p className="font-medium font-mono">{resource}</p>
                      <p className="text-xs text-muted-foreground">
                        Raw value: {value} (binary: {(value as number).toString(2).padStart(6, '0')})
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {getPermissionActions(value as number).map((action) => (
                        <Badge key={action} variant="secondary">
                          {action}
                        </Badge>
                      ))}
                    </div>
                  </div>
                ))}
              </div>

              <div className="rounded-lg bg-slate-50 p-4">
                <p className="text-sm font-medium mb-2">Action Bit Values</p>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(ACTION_VALUES).map(([action, bit]) => (
                    <code key={action} className="rounded bg-slate-200 px-2 py-1 text-xs">
                      {action}={bit}
                    </code>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <p className="text-muted-foreground">No embedded policy found in token</p>
          )}
        </CardContent>
      </Card>

      {/* Raw Payload */}
      <Card>
        <CardHeader>
          <CardTitle>Raw JWT Payload</CardTitle>
          <CardDescription>
            The decoded payload section of your JWT token
          </CardDescription>
        </CardHeader>
        <CardContent>
          <pre className="rounded-lg bg-slate-900 p-4 text-xs text-slate-100 overflow-auto max-h-96">
            {payload ? JSON.stringify(payload, null, 2) : 'No token to decode'}
          </pre>
        </CardContent>
      </Card>
    </div>
  )
}
