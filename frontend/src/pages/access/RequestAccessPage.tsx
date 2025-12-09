import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { api } from '@/services/api'
import { useToast } from '@/hooks/use-toast'

export default function RequestAccessPage() {
  const navigate = useNavigate()
  const { toast } = useToast()
  const [selectedApp, setSelectedApp] = useState<string | null>(null)
  const [selectedEntitlements, setSelectedEntitlements] = useState<string[]>([])
  const [justification, setJustification] = useState('')
  
  const { data: applicationsData } = useQuery({
    queryKey: ['applications'],
    queryFn: () => api.getApplications(),
  })
  
  const { data: entitlementsData } = useQuery({
    queryKey: ['entitlements', selectedApp],
    queryFn: () => api.getApplicationEntitlements(selectedApp!),
    enabled: !!selectedApp,
  })
  
  // Handle paginated responses
  const applications = applicationsData?.results || applicationsData || []
  const entitlements = entitlementsData?.results || entitlementsData || []
  
  const createRequest = useMutation({
    mutationFn: (data: any) => api.createRequest(data),
    onSuccess: async (response) => {
      await api.submitRequest(response.id)
      toast({ title: 'Request submitted successfully' })
      navigate('/my-requests')
    },
    onError: () => {
      toast({ title: 'Failed to create request', variant: 'destructive' })
    },
  })
  
  const handleSubmit = () => {
    if (!selectedApp || selectedEntitlements.length === 0 || !justification) {
      toast({ title: 'Please fill all fields', variant: 'destructive' })
      return
    }
    
    const selectedEnt = Array.isArray(entitlements) ? entitlements.find((e: any) => selectedEntitlements.includes(e.id)) : null
    
    createRequest.mutate({
      application: selectedApp,
      entitlement_ids: selectedEntitlements,
      requested_resource: selectedEnt?.hex_resource || '',
      requested_actions: selectedEnt?.hex_actions || ['read'],
      business_justification: justification,
    })
  }
  
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Request Access</h2>
        <p className="text-muted-foreground">Submit a new access request</p>
      </div>
      
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>1. Select Application</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {Array.isArray(applications) && applications.map((app: any) => (
              <div
                key={app.id}
                onClick={() => {
                  setSelectedApp(app.id)
                  setSelectedEntitlements([])
                }}
                className={`cursor-pointer rounded-lg border p-4 transition-colors ${
                  selectedApp === app.id ? 'border-primary bg-primary/5' : 'hover:border-gray-300'
                }`}
              >
                <p className="font-medium">{app.name}</p>
                <p className="text-sm text-muted-foreground">{app.code}</p>
              </div>
            ))}
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader>
            <CardTitle>2. Select Entitlements</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {!selectedApp ? (
              <p className="text-muted-foreground">Select an application first</p>
            ) : !Array.isArray(entitlements) || entitlements.length === 0 ? (
              <p className="text-muted-foreground">No entitlements available</p>
            ) : (
              entitlements.map((ent: any) => (
                <div
                  key={ent.id}
                  onClick={() => {
                    setSelectedEntitlements(prev =>
                      prev.includes(ent.id)
                        ? prev.filter(e => e !== ent.id)
                        : [...prev, ent.id]
                    )
                  }}
                  className={`cursor-pointer rounded-lg border p-4 transition-colors ${
                    selectedEntitlements.includes(ent.id) ? 'border-primary bg-primary/5' : 'hover:border-gray-300'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-medium">{ent.name}</p>
                      <p className="text-sm text-muted-foreground">{ent.description}</p>
                    </div>
                    {ent.is_privileged && (
                      <span className="rounded-full bg-red-100 px-2 py-1 text-xs text-red-800">
                        Privileged
                      </span>
                    )}
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
      
      <Card>
        <CardHeader>
          <CardTitle>3. Business Justification</CardTitle>
        </CardHeader>
        <CardContent>
          <textarea
            value={justification}
            onChange={(e) => setJustification(e.target.value)}
            className="w-full rounded-md border p-3"
            rows={4}
            placeholder="Explain why you need this access..."
          />
        </CardContent>
      </Card>
      
      <div className="flex justify-end gap-4">
        <Button variant="outline" onClick={() => navigate(-1)}>Cancel</Button>
        <Button onClick={handleSubmit} disabled={createRequest.isPending}>
          {createRequest.isPending ? 'Submitting...' : 'Submit Request'}
        </Button>
      </div>
    </div>
  )
}
