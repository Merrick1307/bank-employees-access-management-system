import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Loader2, Shield, ExternalLink } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { api } from '@/services/api'
import { useToast } from '@/hooks/use-toast'

export default function LoginPage() {
  const [searchParams] = useSearchParams()
  const { toast } = useToast()
  const [isOAuthLoading, setIsOAuthLoading] = useState(false)
  
  // Check for OAuth error in URL
  const oauthError = searchParams.get('error')
  const oauthErrorDescription = searchParams.get('error_description')
  
  // OAuth/OIDC Login
  const handleOAuthLogin = async () => {
    setIsOAuthLoading(true)
    try {
      const { authorization_url } = await api.getOAuthAuthorizeUrl()
      window.location.href = authorization_url
    } catch (error: any) {
      toast({
        title: 'Failed to start login',
        description: error.response?.data?.error || 'Could not connect to authentication service',
        variant: 'destructive',
      })
      setIsOAuthLoading(false)
    }
  }
  
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-900 to-slate-800 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-primary">
            <Shield className="h-6 w-6 text-white" />
          </div>
          <CardTitle className="text-2xl">BEAMS</CardTitle>
          <CardDescription>Bank Employee Access Management System</CardDescription>
        </CardHeader>
        
        <CardContent className="space-y-6">
          {/* OAuth Error Alert */}
          {oauthError && (
            <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
              {oauthErrorDescription || oauthError}
            </div>
          )}
          
          {/* OAuth Login */}
          <Button 
            onClick={handleOAuthLogin} 
            className="w-full" 
            size="lg"
            disabled={isOAuthLoading}
          >
            {isOAuthLoading ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <ExternalLink className="mr-2 h-4 w-4" />
            )}
            Sign in with HEX IAM
          </Button>
          
          <p className="text-center text-xs text-muted-foreground">
            Secure authentication powered by HEX IAM
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
