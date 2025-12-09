import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ClipboardCheck, CheckCircle, XCircle } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { api } from '@/services/api'
import { useToast } from '@/hooks/use-toast'

export default function CertificationsPage() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const [selectedItems, setSelectedItems] = useState<string[]>([])
  
  const { data: itemsData, isLoading } = useQuery({
    queryKey: ['certification-items'],
    queryFn: () => api.getMyCertificationItems(),
  })
  
  // Handle paginated responses
  const items = itemsData?.results || itemsData || []
  
  const certifyMutation = useMutation({
    mutationFn: (id: string) => api.certifyItem(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['certification-items'] })
      toast({ title: 'Access certified' })
    },
  })
  
  const revokeMutation = useMutation({
    mutationFn: (id: string) => api.revokeItem(id, 'Access no longer needed'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['certification-items'] })
      toast({ title: 'Access revoked' })
    },
  })
  
  const bulkCertifyMutation = useMutation({
    mutationFn: () => api.bulkCertify(selectedItems),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['certification-items'] })
      setSelectedItems([])
      toast({ title: `Certified ${selectedItems.length} items` })
    },
  })
  
  if (isLoading) {
    return <div className="flex items-center justify-center p-8">Loading...</div>
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Access Certifications</h2>
          <p className="text-muted-foreground">Review and certify employee access</p>
        </div>
        {selectedItems.length > 0 && (
          <Button onClick={() => bulkCertifyMutation.mutate()}>
            Certify Selected ({selectedItems.length})
          </Button>
        )}
      </div>
      
      {!Array.isArray(items) || items.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <ClipboardCheck className="h-12 w-12 text-green-500" />
            <h3 className="mt-4 text-lg font-medium">All Certified!</h3>
            <p className="text-muted-foreground">No pending certifications</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {items?.map((item: any) => (
            <Card key={item.id}>
              <CardContent className="p-6">
                <div className="flex items-start gap-4">
                  <input
                    type="checkbox"
                    checked={selectedItems.includes(item.id)}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setSelectedItems([...selectedItems, item.id])
                      } else {
                        setSelectedItems(selectedItems.filter(id => id !== item.id))
                      }
                    }}
                    className="mt-1"
                  />
                  
                  <div className="flex-1">
                    <div className="flex items-start justify-between">
                      <div>
                        <h3 className="font-medium">{item.employee_email}</h3>
                        <p className="text-sm text-muted-foreground">
                          {item.entitlement_info?.entitlement?.name}
                        </p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          {item.entitlement_info?.entitlement?.application_name}
                        </p>
                      </div>
                      
                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => revokeMutation.mutate(item.id)}
                          disabled={revokeMutation.isPending}
                        >
                          <XCircle className="mr-1 h-4 w-4" />
                          Revoke
                        </Button>
                        <Button
                          size="sm"
                          onClick={() => certifyMutation.mutate(item.id)}
                          disabled={certifyMutation.isPending}
                        >
                          <CheckCircle className="mr-1 h-4 w-4" />
                          Certify
                        </Button>
                      </div>
                    </div>
                    
                    {item.risk_score_at_review > 0 && (
                      <div className="mt-2">
                        <span className="rounded-full bg-orange-100 px-2 py-1 text-xs text-orange-800">
                          Risk Score: {item.risk_score_at_review}
                        </span>
                      </div>
                    )}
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
