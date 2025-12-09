import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Loader2, AlertCircle } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { useAuthStore } from '@/stores/auth'
import { useToast } from '@/hooks/use-toast'

function decodeJwt(token: string): Record<string, any> {
  const base64Url = token.split('.')[1]
  const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/')
  const jsonPayload = decodeURIComponent(
    atob(base64)
      .split('')
      .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
      .join('')
  )
  return JSON.parse(jsonPayload)
}

export default function OAuthCallbackPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { setTokens, setUser } = useAuthStore()
  const { toast } = useToast()
  const [error, setError] = useState<string | null>(null)
  const [isProcessing, setIsProcessing] = useState(true)

  useEffect(() => {
    const processCallback = async () => {
      const errorParam = searchParams.get('error')
      const errorDescription = searchParams.get('error_description')
      
      if (errorParam) {
        setError(errorDescription || errorParam)
        setIsProcessing(false)
        return
      }

      const hash = window.location.hash.substring(1)
      if (hash) {
        const params = new URLSearchParams(hash)
        const accessToken = params.get('access_token')
        const refreshToken = params.get('refresh_token')
        const idToken = params.get('id_token')

        if (accessToken) {
          try {
            setTokens(accessToken, refreshToken || undefined, idToken || undefined)

            // Decode user info from JWT instead of API call
            const payload = decodeJwt(accessToken)
            setUser({
              userId: payload.user_id || payload.sub,
              email: payload.sub,
              tenantId: payload.tenant_id,
              role: payload.role || 'user',
              permissions: payload.policy || {},
            })

            toast({
              title: 'Login successful',
              description: `Welcome back, ${payload.sub}`,
            })

            navigate('/dashboard', { replace: true })
            return
          } catch (err: any) {
            console.error('Failed to process OAuth callback:', err)
            setError(err.message || 'Failed to complete authentication')
            setIsProcessing(false)
            return
          }
        }
      }

      setError('No authentication tokens received')
      setIsProcessing(false)
    }

    processCallback()
  }, [searchParams, setTokens, setUser, navigate, toast])

  if (isProcessing) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-900 to-slate-800 p-4">
        <Card className="w-full max-w-md">
          <CardHeader className="text-center">
            <CardTitle className="text-xl">Completing Sign In</CardTitle>
            <CardDescription>Please wait while we authenticate you...</CardDescription>
          </CardHeader>
          <CardContent className="flex justify-center py-8">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-900 to-slate-800 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-destructive/10">
            <AlertCircle className="h-6 w-6 text-destructive" />
          </div>
          <CardTitle className="text-xl">Authentication Failed</CardTitle>
          <CardDescription>{error || 'An unexpected error occurred'}</CardDescription>
        </CardHeader>
        <CardContent className="flex justify-center">
          <Button onClick={() => navigate('/login', { replace: true })}>
            Back to Login
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
