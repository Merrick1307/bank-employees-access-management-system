import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Loader2, Shield, ExternalLink, ChevronDown, ChevronUp } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useAuthStore } from '@/stores/auth'
import { api } from '@/services/api'
import { useToast } from '@/hooks/use-toast'

const loginSchema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(1, 'Password is required'),
  tenantId: z.string().min(1, 'Tenant ID is required'),
})

type LoginForm = z.infer<typeof loginSchema>

export default function LoginPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { setTokens, setUser } = useAuthStore()
  const { toast } = useToast()
  const [isLoading, setIsLoading] = useState(false)
  const [isOAuthLoading, setIsOAuthLoading] = useState(false)
  const [showLegacyLogin, setShowLegacyLogin] = useState(false)
  
  // Check for OAuth error in URL
  const oauthError = searchParams.get('error')
  const oauthErrorDescription = searchParams.get('error_description')
  
  const { register, handleSubmit, formState: { errors } } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
  })
  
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
  
  // Legacy login (with tenant ID)
  const onSubmit = async (data: LoginForm) => {
    setIsLoading(true)
    try {
      const response = await api.login(data.email, data.password, data.tenantId)
      setTokens(response.access_token, response.refresh_token)
      
      const user = await api.getCurrentUser()
      setUser({
        userId: user.user_id,
        email: user.email,
        tenantId: user.tenant_id,
        role: user.role,
        permissions: user.permissions,
      })
      
      toast({ title: 'Login successful', description: `Welcome back, ${user.email}` })
      navigate('/dashboard')
    } catch (error: any) {
      toast({
        title: 'Login failed',
        description: error.response?.data?.error || 'Invalid credentials',
        variant: 'destructive',
      })
    } finally {
      setIsLoading(false)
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
          
          {/* Primary: OAuth Login */}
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
            Sign in with Hexalgon
          </Button>
          
          {/* Divider */}
          <div className="relative">
            <div className="absolute inset-0 flex items-center">
              <span className="w-full border-t" />
            </div>
            <div className="relative flex justify-center text-xs uppercase">
              <span className="bg-card px-2 text-muted-foreground">Or</span>
            </div>
          </div>
          
          {/* Legacy Login Toggle */}
          <Button 
            variant="ghost" 
            className="w-full text-muted-foreground"
            onClick={() => setShowLegacyLogin(!showLegacyLogin)}
          >
            Sign in with email & password
            {showLegacyLogin ? (
              <ChevronUp className="ml-2 h-4 w-4" />
            ) : (
              <ChevronDown className="ml-2 h-4 w-4" />
            )}
          </Button>
          
          {/* Legacy Login Form */}
          {showLegacyLogin && (
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Email</label>
                <Input
                  type="email"
                  placeholder="you@bank.com"
                  {...register('email')}
                />
                {errors.email && (
                  <p className="text-sm text-destructive">{errors.email.message}</p>
                )}
              </div>
              
              <div className="space-y-2">
                <label className="text-sm font-medium">Password</label>
                <Input
                  type="password"
                  placeholder="••••••••"
                  {...register('password')}
                />
                {errors.password && (
                  <p className="text-sm text-destructive">{errors.password.message}</p>
                )}
              </div>
              
              <div className="space-y-2">
                <label className="text-sm font-medium">Tenant ID</label>
                <Input
                  placeholder="your-bank-tenant-id"
                  {...register('tenantId')}
                />
                {errors.tenantId && (
                  <p className="text-sm text-destructive">{errors.tenantId.message}</p>
                )}
              </div>
              
              <Button type="submit" variant="secondary" className="w-full" disabled={isLoading}>
                {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Sign In
              </Button>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
