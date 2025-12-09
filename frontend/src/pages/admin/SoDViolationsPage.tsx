import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { 
  Shield, Search, AlertTriangle, AlertCircle, FileText,
  Clock, CheckCircle, Play, UserPlus, ChevronRight
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { cn } from '@/utils/cn'
import { api } from '@/services/api'

interface Violation {
  id: string
  violationId: string
  employee: { name: string; email: string; title: string; avatar?: string }
  rule: { code: string; name: string; severity: 'high' | 'medium' | 'low' }
  status: 'new' | 'in_progress' | 'resolved' | 'risk_accepted'
  detectedAt: string
  summary: string
  sideA: string
  sideB: string
}

const mockViolations: Violation[] = [
  {
    id: '1',
    violationId: 'SOD-84215',
    employee: { name: 'Emily Carter', email: 'emily.carter@bank.com', title: 'Accounts Payable Clerk' },
    rule: { code: 'SOD-PAY-001', name: 'Procure-to-Pay Conflict', severity: 'high' },
    status: 'new',
    detectedAt: '2023-10-26 09:15 AM',
    summary: "User has conflicting permissions for 'Create Vendor' and 'Approve Vendor Payment' in the AP system.",
    sideA: 'Create Vendor',
    sideB: 'Approve Vendor Payment'
  },
  {
    id: '2',
    violationId: 'SOD-84210',
    employee: { name: 'Marcus Rivera', email: 'marcus.rivera@bank.com', title: 'Treasury Analyst' },
    rule: { code: 'SOD-TRX-002', name: 'Treasury Transaction Controls', severity: 'medium' },
    status: 'in_progress',
    detectedAt: '2023-10-25 02:30 PM',
    summary: 'Can both initiate and approve wire transfers above $50,000.',
    sideA: 'Initiate Wire Transfer',
    sideB: 'Approve Wire Transfer'
  },
  {
    id: '3',
    violationId: 'SOD-84209',
    employee: { name: 'Sarah Jenkins', email: 'sarah.jenkins@bank.com', title: 'Senior Accountant' },
    rule: { code: 'SOD-PAY-001', name: 'Procure-to-Pay Conflict', severity: 'medium' },
    status: 'resolved',
    detectedAt: '2023-10-25 10:00 AM',
    summary: 'Conflicting vendor management and payment approval access.',
    sideA: 'Manage Vendors',
    sideB: 'Release Payments'
  },
  {
    id: '4',
    violationId: 'SOD-84198',
    employee: { name: 'David Chen', email: 'david.chen@bank.com', title: 'IT Support' },
    rule: { code: 'SOD-SYS-005', name: 'System Admin Conflict', severity: 'low' },
    status: 'risk_accepted',
    detectedAt: '2023-10-22 11:45 AM',
    summary: 'Has both user provisioning and system admin access.',
    sideA: 'Provision Users',
    sideB: 'Admin System Config'
  }
]

const statusConfig = {
  new: { label: 'New', color: 'bg-red-100 text-red-800', icon: AlertCircle },
  in_progress: { label: 'In Progress', color: 'bg-blue-100 text-blue-800', icon: Clock },
  resolved: { label: 'Resolved', color: 'bg-green-100 text-green-800', icon: CheckCircle },
  risk_accepted: { label: 'Risk Accepted', color: 'bg-orange-100 text-orange-800', icon: Shield },
}

const severityConfig = {
  high: { color: 'text-red-600 bg-red-50', label: 'High' },
  medium: { color: 'text-orange-500 bg-orange-50', label: 'Medium' },
  low: { color: 'text-blue-500 bg-blue-50', label: 'Low' },
}

export default function SoDViolationsPage() {
  const [selectedViolation, setSelectedViolation] = useState<Violation | null>(mockViolations[0])
  const [searchQuery, setSearchQuery] = useState('')

  const stats = {
    total: mockViolations.length,
    newAlerts: mockViolations.filter(v => v.status === 'new').length,
    highRisk: mockViolations.filter(v => v.rule.severity === 'high').length,
    avgRemediation: '4.2 Days'
  }

  return (
    <div className="flex h-[calc(100vh-120px)]">
      {/* Main Content */}
      <div className="flex-1 p-6 overflow-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">SoD Violation Monitoring</h1>
            <p className="text-muted-foreground">Track and remediate segregation of duties violations</p>
          </div>
          <Button>
            <FileText className="h-4 w-4 mr-2" /> Generate Report
          </Button>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          <Card>
            <CardContent className="pt-6">
              <p className="text-sm font-medium text-muted-foreground">Total Active Violations</p>
              <p className="text-3xl font-bold">{stats.total}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-6">
              <p className="text-sm font-medium text-muted-foreground">New Alerts (24h)</p>
              <p className="text-3xl font-bold">{stats.newAlerts}</p>
            </CardContent>
          </Card>
          <Card className="border-red-200">
            <CardContent className="pt-6">
              <p className="text-sm font-medium text-muted-foreground">High-Risk Conflicts</p>
              <p className="text-3xl font-bold text-red-600">{stats.highRisk}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-6">
              <p className="text-sm font-medium text-muted-foreground">Avg Remediation</p>
              <p className="text-3xl font-bold">{stats.avgRemediation}</p>
            </CardContent>
          </Card>
        </div>

        {/* Violations List */}
        <Card>
          <CardHeader className="border-b">
            <div className="flex items-center justify-between">
              <CardTitle>Violations List</CardTitle>
              <div className="relative w-64">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                <Input
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search violations..."
                  className="pl-10 h-9"
                />
              </div>
            </div>
          </CardHeader>
          <CardContent className="p-0">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 text-xs uppercase">
                <tr>
                  <th className="px-6 py-3 text-left font-medium text-gray-500">Violation ID</th>
                  <th className="px-6 py-3 text-left font-medium text-gray-500">Employee</th>
                  <th className="px-6 py-3 text-left font-medium text-gray-500">Risk Level</th>
                  <th className="px-6 py-3 text-left font-medium text-gray-500">Status</th>
                  <th className="px-6 py-3 text-left font-medium text-gray-500">Date Detected</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {mockViolations.map((violation) => {
                  const StatusIcon = statusConfig[violation.status].icon
                  return (
                    <tr
                      key={violation.id}
                      onClick={() => setSelectedViolation(violation)}
                      className={cn(
                        "hover:bg-primary/5 cursor-pointer",
                        selectedViolation?.id === violation.id && "bg-primary/10"
                      )}
                    >
                      <td className="px-6 py-4 font-mono text-xs">{violation.violationId}</td>
                      <td className="px-6 py-4 font-medium">{violation.employee.name}</td>
                      <td className="px-6 py-4">
                        <span className={cn(
                          "px-2.5 py-0.5 rounded-full text-xs font-semibold",
                          severityConfig[violation.rule.severity].color
                        )}>
                          {severityConfig[violation.rule.severity].label}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <span className={cn(
                          "inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium",
                          statusConfig[violation.status].color
                        )}>
                          <StatusIcon className="h-3 w-3" />
                          {statusConfig[violation.status].label}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-muted-foreground">{violation.detectedAt.split(' ')[0]}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </CardContent>
        </Card>
      </div>

      {/* Details Panel */}
      {selectedViolation && (
        <aside className="w-96 border-l bg-white p-6 overflow-auto">
          <div className="flex items-start justify-between mb-4">
            <div>
              <p className="text-xs text-muted-foreground font-mono">{selectedViolation.violationId}</p>
              <h2 className="text-lg font-bold mt-1">Violation Details</h2>
            </div>
            <span className={cn(
              "px-2.5 py-0.5 rounded-full text-xs font-semibold",
              severityConfig[selectedViolation.rule.severity].color
            )}>
              {severityConfig[selectedViolation.rule.severity].label} Risk
            </span>
          </div>

          <div className="space-y-6">
            <div>
              <h4 className="text-sm font-bold text-muted-foreground">Summary</h4>
              <p className="mt-1 text-sm">{selectedViolation.summary}</p>
            </div>

            <div>
              <h4 className="text-sm font-bold text-muted-foreground">Policy Violated</h4>
              <p className="mt-1 text-sm font-medium">{selectedViolation.rule.name}</p>
              <p className="text-xs text-muted-foreground">{selectedViolation.rule.code}</p>
            </div>

            <div>
              <h4 className="text-sm font-bold text-muted-foreground">Involved Employee</h4>
              <div className="flex items-center gap-3 mt-2 p-3 bg-gray-50 rounded-lg">
                <div className="w-10 h-10 rounded-full bg-primary/20 flex items-center justify-center text-primary font-bold">
                  {selectedViolation.employee.name.split(' ').map(n => n[0]).join('')}
                </div>
                <div>
                  <p className="font-semibold text-sm">{selectedViolation.employee.name}</p>
                  <p className="text-xs text-muted-foreground">{selectedViolation.employee.title}</p>
                </div>
              </div>
            </div>

            <div>
              <h4 className="text-sm font-bold text-muted-foreground">Conflicting Access</h4>
              <div className="mt-2 space-y-2">
                <div className="p-2 bg-red-50 rounded border border-red-200 text-sm">
                  <span className="text-red-600 font-medium">Side A:</span> {selectedViolation.sideA}
                </div>
                <div className="p-2 bg-orange-50 rounded border border-orange-200 text-sm">
                  <span className="text-orange-600 font-medium">Side B:</span> {selectedViolation.sideB}
                </div>
              </div>
            </div>

            <div>
              <h4 className="text-sm font-bold text-muted-foreground">Audit Trail</h4>
              <ul className="mt-2 space-y-3 border-l-2 border-gray-200 pl-4">
                <li className="relative">
                  <span className="absolute -left-[22px] top-1 w-2.5 h-2.5 bg-primary rounded-full ring-4 ring-white" />
                  <p className="text-sm font-semibold">Violation Detected</p>
                  <time className="text-xs text-muted-foreground">{selectedViolation.detectedAt}</time>
                </li>
                <li className="relative">
                  <span className="absolute -left-[22px] top-1 w-2.5 h-2.5 bg-gray-300 rounded-full ring-4 ring-white" />
                  <p className="text-sm">Notification sent to Compliance</p>
                  <time className="text-xs text-muted-foreground">Oct 26, 2023, 09:16 AM</time>
                </li>
              </ul>
            </div>
          </div>

          <hr className="my-6" />

          <div>
            <h4 className="text-sm font-bold text-muted-foreground mb-3">Remediation Actions</h4>
            <div className="space-y-2">
              <Button className="w-full">
                <Play className="h-4 w-4 mr-2" /> Start Investigation
              </Button>
              <Button variant="outline" className="w-full">
                <UserPlus className="h-4 w-4 mr-2" /> Assign Case
              </Button>
            </div>
          </div>
        </aside>
      )}
    </div>
  )
}
