import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { CheckCircle, XCircle } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { api } from '@/services/api'
import { useToast } from '@/hooks/use-toast'

export default function PendingApprovalsPage() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  
  const { data: approvalsData, isLoading } = useQuery({
    queryKey: ['pending-approvals'],
    queryFn: () => api.getPendingApprovals(),
  })
  
  // Handle paginated responses
  const approvals = approvalsData?.results || approvalsData || []
  
  const approveMutation = useMutation({
    mutationFn: (id: string) => api.approveRequest(id, 'Approved'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pending-approvals'] })
      toast({ title: 'Request approved' })
    },
  })
  
  const rejectMutation = useMutation({
    mutationFn: (id: string) => api.rejectRequest(id, 'Rejected by manager'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pending-approvals'] })
      toast({ title: 'Request rejected' })
    },
  })
  
  if (isLoading) {
    return <div className="flex items-center justify-center p-8">Loading...</div>
  }
  
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Pending Approvals</h2>
        <p className="text-muted-foreground">Review and approve access requests</p>
      </div>
      
      {!Array.isArray(approvals) || approvals.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <CheckCircle className="h-12 w-12 text-green-500" />
            <h3 className="mt-4 text-lg font-medium">All Caught Up!</h3>
            <p className="text-muted-foreground">No pending approvals</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {approvals?.map((request: any) => (
            <Card key={request.id}>
              <CardContent className="p-6">
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="font-medium">{request.request_number}</h3>
                    <p className="text-sm text-muted-foreground">
                      {request.requester_email} requesting access to {request.application_name}
                    </p>
                    <div className="mt-2">
                      <p className="text-sm"><strong>Resource:</strong> {request.requested_resource}</p>
                      <p className="text-sm"><strong>Actions:</strong> {request.requested_actions.join(', ')}</p>
                    </div>
                  </div>
                  
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => rejectMutation.mutate(request.id)}
                      disabled={rejectMutation.isPending}
                    >
                      <XCircle className="mr-1 h-4 w-4" />
                      Reject
                    </Button>
                    <Button
                      size="sm"
                      onClick={() => approveMutation.mutate(request.id)}
                      disabled={approveMutation.isPending}
                    >
                      <CheckCircle className="mr-1 h-4 w-4" />
                      Approve
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
