import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { 
  Shield, Plus, Search, AlertTriangle, AlertCircle, 
  Info, ChevronDown, History, Edit, MoreVertical
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { cn } from '@/utils/cn'

interface SoDPolicy {
  id: string
  code: string
  name: string
  description: string
  status: 'active' | 'inactive' | 'draft'
  severity: 'critical' | 'high' | 'medium' | 'low'
  sideADescription: string
  sideBDescription: string
  regulatoryReference: string
  lastModified: string
  modifiedBy: string
}

const mockPolicies: SoDPolicy[] = [
  {
    id: '1',
    code: 'SOD-PAY-001',
    name: 'Procure-to-Pay Conflict',
    description: 'Prevents users from both creating vendors and approving payments',
    status: 'active',
    severity: 'critical',
    sideADescription: 'Create Vendor',
    sideBDescription: 'Approve Payment',
    regulatoryReference: 'SOX Section 404',
    lastModified: '2024-05-10 09:30 AM',
    modifiedBy: 'Alex Johnson'
  },
  {
    id: '2',
    code: 'SOD-TRX-002',
    name: 'Treasury Transaction Controls',
    description: 'Ensures high-value transactions are not created and approved by the same individual',
    status: 'active',
    severity: 'high',
    sideADescription: 'Create Transaction',
    sideBDescription: 'Approve Transaction',
    regulatoryReference: 'SOX Section 302',
    lastModified: '2024-05-08 11:00 AM',
    modifiedBy: 'Sarah Chen'
  },
  {
    id: '3',
    code: 'SOD-CUS-003',
    name: 'Customer Data Privacy',
    description: 'Controls access to sensitive customer PII data',
    status: 'inactive',
    severity: 'high',
    sideADescription: 'View Customer PII',
    sideBDescription: 'Export Customer Data',
    regulatoryReference: 'GLBA',
    lastModified: '2024-04-22 02:45 PM',
    modifiedBy: 'Mike Torres'
  },
  {
    id: '4',
    code: 'SOD-VND-004',
    name: 'New Vendor Approval',
    description: 'Segregates vendor creation from first payment approval',
    status: 'draft',
    severity: 'medium',
    sideADescription: 'Onboard Vendor',
    sideBDescription: 'First Payment Release',
    regulatoryReference: 'Internal Policy',
    lastModified: '2024-03-15 04:15 PM',
    modifiedBy: 'Sarah Chen'
  }
]

const severityConfig = {
  critical: { icon: AlertCircle, color: 'text-red-600', bg: 'bg-red-100' },
  high: { icon: AlertTriangle, color: 'text-orange-500', bg: 'bg-orange-100' },
  medium: { icon: Info, color: 'text-yellow-500', bg: 'bg-yellow-100' },
  low: { icon: Info, color: 'text-blue-500', bg: 'bg-blue-100' },
}

const statusConfig = {
  active: { label: 'Active', color: 'bg-green-100 text-green-800' },
  inactive: { label: 'Inactive', color: 'bg-gray-100 text-gray-800' },
  draft: { label: 'Draft', color: 'bg-yellow-100 text-yellow-800' },
}

export default function SoDPoliciesPage() {
  const [selectedPolicy, setSelectedPolicy] = useState<SoDPolicy | null>(mockPolicies[1])
  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [severityFilter, setSeverityFilter] = useState<string>('all')

  const filteredPolicies = mockPolicies.filter(policy => {
    if (searchQuery && !policy.name.toLowerCase().includes(searchQuery.toLowerCase())) return false
    if (statusFilter !== 'all' && policy.status !== statusFilter) return false
    if (severityFilter !== 'all' && policy.severity !== severityFilter) return false
    return true
  })

  return (
    <div className="flex h-[calc(100vh-120px)]">
      {/* Main Content */}
      <div className="flex-1 p-6 overflow-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Segregation of Duties Policies</h1>
            <p className="text-muted-foreground">Manage SoD rules to prevent conflicting access combinations</p>
          </div>
          <Button>
            <Plus className="h-4 w-4 mr-2" /> Create New Policy
          </Button>
        </div>

        {/* Filters */}
        <div className="flex gap-3 mb-4">
          <div className="relative flex-1 max-w-sm">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
            <Input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search policies..."
              className="pl-10"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border px-3 py-2 text-sm"
          >
            <option value="all">Status: All</option>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
            <option value="draft">Draft</option>
          </select>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="rounded-lg border px-3 py-2 text-sm"
          >
            <option value="all">Risk Level: All</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </div>

        {/* Policies Table */}
        <Card>
          <CardContent className="p-0">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="px-6 py-3 text-left font-medium text-gray-500">Policy Name</th>
                  <th className="px-6 py-3 text-left font-medium text-gray-500">Status</th>
                  <th className="px-6 py-3 text-left font-medium text-gray-500">Risk Level</th>
                  <th className="px-6 py-3 text-left font-medium text-gray-500">Last Modified</th>
                  <th className="px-6 py-3 text-right font-medium text-gray-500">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {filteredPolicies.map((policy) => {
                  const SeverityIcon = severityConfig[policy.severity].icon
                  return (
                    <tr
                      key={policy.id}
                      onClick={() => setSelectedPolicy(policy)}
                      className={cn(
                        "hover:bg-gray-50 cursor-pointer",
                        selectedPolicy?.id === policy.id && "bg-primary/5 border-l-4 border-primary"
                      )}
                    >
                      <td className="px-6 py-4">
                        <p className="font-medium">{policy.name}</p>
                        <p className="text-xs text-muted-foreground">{policy.code}</p>
                      </td>
                      <td className="px-6 py-4">
                        <span className={cn(
                          "px-2.5 py-0.5 rounded-full text-xs font-medium",
                          statusConfig[policy.status].color
                        )}>
                          {statusConfig[policy.status].label}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <span className={cn(
                          "inline-flex items-center gap-1 font-semibold text-sm",
                          severityConfig[policy.severity].color
                        )}>
                          <SeverityIcon className="h-4 w-4" />
                          {policy.severity.charAt(0).toUpperCase() + policy.severity.slice(1)}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-muted-foreground">
                        {policy.lastModified}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <Button variant="ghost" size="sm">
                          <Edit className="h-4 w-4" />
                        </Button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </CardContent>
        </Card>
      </div>

      {/* Details Panel */}
      {selectedPolicy && (
        <aside className="w-96 border-l bg-white p-6 overflow-auto">
          <div className="sticky top-0 bg-white pb-4">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-muted-foreground font-mono">{selectedPolicy.code}</p>
                <h2 className="text-lg font-bold mt-1">Policy Details</h2>
              </div>
              <span className={cn(
                "px-2.5 py-0.5 rounded-full text-xs font-medium",
                severityConfig[selectedPolicy.severity].bg,
                severityConfig[selectedPolicy.severity].color
              )}>
                {selectedPolicy.severity.charAt(0).toUpperCase() + selectedPolicy.severity.slice(1)} Risk
              </span>
            </div>
          </div>

          <div className="space-y-6">
            <div>
              <h4 className="text-sm font-medium text-muted-foreground">Description</h4>
              <p className="mt-1 text-sm">{selectedPolicy.description}</p>
            </div>

            <div>
              <h4 className="text-sm font-medium text-muted-foreground">Conflict Rule</h4>
              <div className="mt-2 space-y-2">
                <div className="p-3 bg-red-50 rounded-lg border border-red-200">
                  <p className="text-xs text-red-600 font-medium">Side A</p>
                  <p className="text-sm font-medium text-red-800">{selectedPolicy.sideADescription}</p>
                </div>
                <div className="flex justify-center">
                  <span className="text-xs text-muted-foreground bg-gray-100 px-2 py-1 rounded">
                    CONFLICTS WITH
                  </span>
                </div>
                <div className="p-3 bg-orange-50 rounded-lg border border-orange-200">
                  <p className="text-xs text-orange-600 font-medium">Side B</p>
                  <p className="text-sm font-medium text-orange-800">{selectedPolicy.sideBDescription}</p>
                </div>
              </div>
            </div>

            <div>
              <h4 className="text-sm font-medium text-muted-foreground">Regulatory Reference</h4>
              <p className="mt-1 text-sm">{selectedPolicy.regulatoryReference}</p>
            </div>

            <div>
              <h4 className="text-sm font-medium text-muted-foreground">Status</h4>
              <span className={cn(
                "mt-1 inline-flex px-2.5 py-0.5 rounded-full text-xs font-medium",
                statusConfig[selectedPolicy.status].color
              )}>
                {statusConfig[selectedPolicy.status].label}
              </span>
            </div>
          </div>

          <hr className="my-6" />

          {/* Version History */}
          <div>
            <h3 className="font-bold mb-4">Version History</h3>
            <ul className="space-y-4">
              <li className="flex gap-3">
                <div className="flex-shrink-0">
                  <span className="flex items-center justify-center w-8 h-8 rounded-full bg-primary/10 text-primary">
                    <History className="h-4 w-4" />
                  </span>
                </div>
                <div>
                  <p className="text-sm font-medium">Policy Activated</p>
                  <p className="text-xs text-muted-foreground">by {selectedPolicy.modifiedBy}</p>
                </div>
              </li>
              <li className="flex gap-3">
                <div className="flex-shrink-0">
                  <span className="flex items-center justify-center w-8 h-8 rounded-full bg-gray-100 text-gray-500">
                    <Edit className="h-4 w-4" />
                  </span>
                </div>
                <div>
                  <p className="text-sm font-medium">Risk level updated</p>
                  <p className="text-xs text-muted-foreground">{selectedPolicy.lastModified}</p>
                </div>
              </li>
            </ul>
          </div>

          <hr className="my-6" />

          {/* Risk Acceptance Log */}
          <div>
            <h3 className="font-bold mb-4">Risk Acceptance Log</h3>
            <div className="text-center p-4 bg-gray-50 rounded-lg">
              <Shield className="h-8 w-8 text-gray-400 mx-auto" />
              <p className="mt-2 text-sm text-muted-foreground">
                No approved exceptions for this policy.
              </p>
            </div>
          </div>
        </aside>
      )}
    </div>
  )
}
