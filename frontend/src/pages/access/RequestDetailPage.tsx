import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { api } from '@/services/api'

export default function RequestDetailPage() {
  const { id } = useParams<{ id: string }>()
  
  const { data: request, isLoading } = useQuery({
    queryKey: ['request', id],
    queryFn: () => api.getRequest(id!),
    enabled: !!id,
  })
  
  if (isLoading) {
    return <div className="flex items-center justify-center p-8">Loading...</div>
  }
  
  if (!request) {
    return <div className="p-8">Request not found</div>
  }
  
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">{request.request_number}</h2>
        <p className="text-muted-foreground">{request.application_name}</p>
      </div>
      
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Request Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-sm font-medium text-muted-foreground">Status</p>
              <p>{request.status_display}</p>
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Type</p>
              <p>{request.request_type_display}</p>
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Requester</p>
              <p>{request.requester_email}</p>
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Submitted</p>
              <p>{request.submitted_at ? new Date(request.submitted_at).toLocaleString() : 'Not submitted'}</p>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader>
            <CardTitle>Business Justification</CardTitle>
          </CardHeader>
          <CardContent>
            <p>{request.business_justification}</p>
          </CardContent>
        </Card>
      </div>
      
      <Card>
        <CardHeader>
          <CardTitle>Approval Steps</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {request.approval_steps?.map((step: any) => (
              <div key={step.id} className="flex items-center justify-between rounded-lg border p-4">
                <div>
                  <p className="font-medium">{step.step_type_display}</p>
                  <p className="text-sm text-muted-foreground">
                    Assigned to: {step.assigned_to_email || 'Unassigned'}
                  </p>
                </div>
                <span className={`rounded-full px-2 py-1 text-xs ${
                  step.status === 'approved' ? 'bg-green-100 text-green-800' :
                  step.status === 'rejected' ? 'bg-red-100 text-red-800' :
                  'bg-yellow-100 text-yellow-800'
                }`}>
                  {step.status_display}
                </span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
