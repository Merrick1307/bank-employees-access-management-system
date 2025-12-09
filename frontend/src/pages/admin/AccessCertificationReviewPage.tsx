import { useState } from 'react'
import { 
  ChevronDown, ChevronUp, CheckCircle, XCircle, Clock,
  AlertTriangle, Search, Filter, Download
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { cn } from '@/utils/cn'

interface CertificationItem {
  id: string
  employee: { name: string; email: string }
  dueDate: string
  status: 'overdue' | 'pending' | 'completed'
  progress: { reviewed: number; total: number }
  accessItems?: AccessItem[]
}

interface AccessItem {
  id: string
  resourceName: string
  accessLevel: string
  lastUsed: string
  justification: string
}

const mockCertifications: CertificationItem[] = [
  {
    id: '1',
    employee: { name: 'Robert Fox', email: 'robert.fox@bank.com' },
    dueDate: 'Oct 25, 2023',
    status: 'overdue',
    progress: { reviewed: 8, total: 15 },
    accessItems: [
      { id: '1a', resourceName: 'Core Banking System', accessLevel: 'Admin', lastUsed: 'Oct 28, 2023', justification: '' },
      { id: '1b', resourceName: 'CRM Database', accessLevel: 'Read-Only', lastUsed: 'Sep 15, 2023', justification: '' },
    ]
  },
  {
    id: '2',
    employee: { name: 'Darlene Robertson', email: 'darlene.robertson@bank.com' },
    dueDate: 'Nov 15, 2023',
    status: 'pending',
    progress: { reviewed: 0, total: 8 },
    accessItems: [
      { id: '2a', resourceName: 'Core Banking System', accessLevel: 'Admin', lastUsed: 'Oct 28, 2023', justification: '' },
      { id: '2b', resourceName: 'CRM Database', accessLevel: 'Read-Only', lastUsed: 'Sep 15, 2023', justification: '' },
      { id: '2c', resourceName: 'Loan Origination', accessLevel: 'Write', lastUsed: 'Oct 30, 2023', justification: '' },
    ]
  },
  {
    id: '3',
    employee: { name: 'Jenny Wilson', email: 'jenny.wilson@bank.com' },
    dueDate: 'Nov 10, 2023',
    status: 'completed',
    progress: { reviewed: 12, total: 12 },
  }
]

const statusConfig = {
  overdue: { label: 'Overdue', color: 'bg-red-100 text-red-800', icon: AlertTriangle },
  pending: { label: 'Pending', color: 'bg-yellow-100 text-yellow-800', icon: Clock },
  completed: { label: 'Completed', color: 'bg-green-100 text-green-800', icon: CheckCircle },
}

export default function AccessCertificationReviewPage() {
  const [expandedRow, setExpandedRow] = useState<string | null>('2')
  const [selectedItems, setSelectedItems] = useState<string[]>([])
  const [searchQuery, setSearchQuery] = useState('')

  const stats = {
    totalReviews: mockCertifications.length,
    overdue: mockCertifications.filter(c => c.status === 'overdue').length,
    pending: mockCertifications.filter(c => c.status === 'pending').length,
    completed: mockCertifications.filter(c => c.status === 'completed').length,
  }

  const toggleRow = (id: string) => {
    setExpandedRow(expandedRow === id ? null : id)
  }

  const toggleSelectAll = () => {
    if (selectedItems.length > 0) {
      setSelectedItems([])
    } else {
      setSelectedItems(mockCertifications.map(c => c.id))
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Access Certification Review</h1>
          <p className="text-muted-foreground">Review and certify employee access as part of compliance requirements</p>
        </div>
        <Button variant="outline">
          <Download className="h-4 w-4 mr-2" /> Export Report
        </Button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        <Card>
          <CardContent className="pt-6">
            <p className="text-sm font-medium text-muted-foreground">Total Reviews</p>
            <p className="text-3xl font-bold">{stats.totalReviews}</p>
          </CardContent>
        </Card>
        <Card className="border-red-200">
          <CardContent className="pt-6">
            <p className="text-sm font-medium text-red-600">Overdue</p>
            <p className="text-3xl font-bold text-red-600">{stats.overdue}</p>
          </CardContent>
        </Card>
        <Card className="border-yellow-200">
          <CardContent className="pt-6">
            <p className="text-sm font-medium text-yellow-600">Pending</p>
            <p className="text-3xl font-bold text-yellow-600">{stats.pending}</p>
          </CardContent>
        </Card>
        <Card className="border-green-200">
          <CardContent className="pt-6">
            <p className="text-sm font-medium text-green-600">Completed</p>
            <p className="text-3xl font-bold text-green-600">{stats.completed}</p>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <div className="flex gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
          <Input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search employees..."
            className="pl-10"
          />
        </div>
        <Button variant="outline">
          <Filter className="h-4 w-4 mr-2" /> Filter
        </Button>
      </div>

      {/* Certification Table */}
      <Card>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b">
              <tr>
                <th className="px-4 py-3 text-left">
                  <input
                    type="checkbox"
                    checked={selectedItems.length === mockCertifications.length}
                    onChange={toggleSelectAll}
                    className="rounded"
                  />
                </th>
                <th className="px-4 py-3 text-left font-medium text-gray-500">Employee</th>
                <th className="px-4 py-3 text-left font-medium text-gray-500">Due Date</th>
                <th className="px-4 py-3 text-left font-medium text-gray-500">Status</th>
                <th className="px-4 py-3 text-left font-medium text-gray-500">Progress</th>
                <th className="px-4 py-3 text-right font-medium text-gray-500">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {mockCertifications.map((cert) => {
                const StatusIcon = statusConfig[cert.status].icon
                const isExpanded = expandedRow === cert.id

                return (
                  <>
                    <tr key={cert.id} className="hover:bg-gray-50">
                      <td className="px-4 py-4">
                        <input
                          type="checkbox"
                          checked={selectedItems.includes(cert.id)}
                          onChange={() => {
                            setSelectedItems(prev =>
                              prev.includes(cert.id)
                                ? prev.filter(id => id !== cert.id)
                                : [...prev, cert.id]
                            )
                          }}
                          className="rounded"
                        />
                      </td>
                      <td className="px-4 py-4 font-medium">{cert.employee.name}</td>
                      <td className={cn(
                        "px-4 py-4",
                        cert.status === 'overdue' && "text-red-600"
                      )}>
                        {cert.dueDate}
                      </td>
                      <td className="px-4 py-4">
                        <span className={cn(
                          "inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium",
                          statusConfig[cert.status].color
                        )}>
                          <StatusIcon className="h-3 w-3" />
                          {statusConfig[cert.status].label}
                        </span>
                      </td>
                      <td className="px-4 py-4">
                        {cert.progress.reviewed} / {cert.progress.total} Reviewed
                      </td>
                      <td className="px-4 py-4 text-right">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => toggleRow(cert.id)}
                          disabled={cert.status === 'completed'}
                        >
                          {cert.status === 'completed' ? 'View Details' : 'Review Access'}
                          {isExpanded ? (
                            <ChevronUp className="ml-1 h-4 w-4" />
                          ) : (
                            <ChevronDown className="ml-1 h-4 w-4" />
                          )}
                        </Button>
                      </td>
                    </tr>

                    {/* Expanded Row */}
                    {isExpanded && cert.accessItems && (
                      <tr className="bg-gray-50">
                        <td colSpan={6} className="p-0">
                          <div className="p-4">
                            <h4 className="font-semibold mb-3">Access Details for {cert.employee.name}</h4>
                            <table className="w-full bg-white rounded-lg overflow-hidden border">
                              <thead className="bg-gray-100 text-xs uppercase">
                                <tr>
                                  <th className="px-4 py-2 text-left font-medium">Resource Name</th>
                                  <th className="px-4 py-2 text-left font-medium">Access Level</th>
                                  <th className="px-4 py-2 text-left font-medium">Last Used</th>
                                  <th className="px-4 py-2 text-left font-medium">Business Justification</th>
                                  <th className="px-4 py-2 text-center font-medium">Actions</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y">
                                {cert.accessItems.map((item) => (
                                  <tr key={item.id}>
                                    <td className="px-4 py-3">{item.resourceName}</td>
                                    <td className="px-4 py-3">{item.accessLevel}</td>
                                    <td className="px-4 py-3 text-muted-foreground">{item.lastUsed}</td>
                                    <td className="px-4 py-3">
                                      <Input
                                        placeholder="Required for approval..."
                                        className="h-8 text-sm"
                                      />
                                    </td>
                                    <td className="px-4 py-3">
                                      <div className="flex items-center justify-center gap-2">
                                        <Button
                                          size="sm"
                                          variant="outline"
                                          className="text-green-600 border-green-600 hover:bg-green-50"
                                        >
                                          <CheckCircle className="h-3 w-3 mr-1" /> Approve
                                        </Button>
                                        <Button
                                          size="sm"
                                          variant="outline"
                                          className="text-red-600 border-red-600 hover:bg-red-50"
                                        >
                                          <XCircle className="h-3 w-3 mr-1" /> Revoke
                                        </Button>
                                      </div>
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </td>
                      </tr>
                    )}
                  </>
                )
              })}
            </tbody>
          </table>

          {/* Pagination & Bulk Actions */}
          <div className="p-4 flex items-center justify-between border-t">
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                disabled={selectedItems.length === 0}
                className="bg-green-600 hover:bg-green-700"
              >
                Bulk Approve
              </Button>
              <Button
                size="sm"
                variant="destructive"
                disabled={selectedItems.length === 0}
              >
                Bulk Revoke
              </Button>
              <span className="text-sm text-muted-foreground ml-2">
                {selectedItems.length} items selected
              </span>
            </div>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <span>Rows per page: 10</span>
              <span className="px-2">1-3 of 15</span>
              <Button variant="ghost" size="icon" className="h-8 w-8">
                <ChevronDown className="h-4 w-4 rotate-90" />
              </Button>
              <Button variant="ghost" size="icon" className="h-8 w-8">
                <ChevronDown className="h-4 w-4 -rotate-90" />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
