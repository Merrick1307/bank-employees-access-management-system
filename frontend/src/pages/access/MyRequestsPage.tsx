import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { FileText, Clock, CheckCircle, XCircle } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { api } from '@/services/api'

const statusIcons: Record<string, any> = {
  pending: Clock,
  approved: CheckCircle,
  rejected: XCircle,
  provisioned: CheckCircle,
}

const statusColors: Record<string, string> = {
  pending: 'text-yellow-600 bg-yellow-100',
  in_review: 'text-blue-600 bg-blue-100',
  approved: 'text-green-600 bg-green-100',
  rejected: 'text-red-600 bg-red-100',
  provisioned: 'text-green-600 bg-green-100',
  cancelled: 'text-gray-600 bg-gray-100',
}

export default function MyRequestsPage() {
  const { data: requestsData, isLoading } = useQuery({
    queryKey: ['my-requests'],
    queryFn: () => api.getMyRequests(),
  })
  
  // Handle paginated responses
  const requests = requestsData?.results || requestsData || []
  
  if (isLoading) {
    return <div className="flex items-center justify-center p-8">Loading...</div>
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">My Requests</h2>
          <p className="text-muted-foreground">Track your access requests</p>
        </div>
        <Button asChild>
          <Link to="/request-access">New Request</Link>
        </Button>
      </div>
      
      {!Array.isArray(requests) || requests.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <FileText className="h-12 w-12 text-muted-foreground" />
            <h3 className="mt-4 text-lg font-medium">No Requests Yet</h3>
            <p className="text-muted-foreground">Submit your first access request</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {requests?.map((request: any) => {
            const StatusIcon = statusIcons[request.status] || FileText
            return (
              <Card key={request.id}>
                <CardContent className="flex items-center justify-between p-6">
                  <div className="flex items-center gap-4">
                    <div className={`rounded-full p-2 ${statusColors[request.status] || 'bg-gray-100'}`}>
                      <StatusIcon className="h-5 w-5" />
                    </div>
                    <div>
                      <Link to={`/requests/${request.id}`} className="font-medium hover:underline">
                        {request.request_number}
                      </Link>
                      <p className="text-sm text-muted-foreground">{request.application_name}</p>
                    </div>
                  </div>
                  
                  <div className="text-right">
                    <span className={`inline-flex rounded-full px-2 py-1 text-xs font-medium ${statusColors[request.status] || 'bg-gray-100'}`}>
                      {request.status_display}
                    </span>
                    <p className="mt-1 text-sm text-muted-foreground">
                      {new Date(request.created_at).toLocaleDateString()}
                    </p>
                  </div>
                </CardContent>
              </Card>
            )
          })}
        </div>
      )}
    </div>
  )
}
