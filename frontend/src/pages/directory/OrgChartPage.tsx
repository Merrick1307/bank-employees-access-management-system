import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { ArrowLeft, ChevronDown, ChevronRight, Users } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { api } from '@/services/api'

interface OrgNode {
  id: string
  name: string
  title: string
  department: string
  email: string
  children?: OrgNode[]
}

function OrgNodeComponent({ node, level = 0 }: { node: OrgNode; level?: number }) {
  const [expanded, setExpanded] = useState(level < 2)
  const navigate = useNavigate()
  const hasChildren = node.children && node.children.length > 0
  
  const getInitials = (name: string) => {
    return name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)
  }
  
  return (
    <div className="relative">
      <div
        className={`
          flex items-center gap-3 p-3 rounded-lg border bg-card cursor-pointer
          hover:shadow-md transition-shadow
          ${level === 0 ? 'border-primary' : 'border-border'}
        `}
        onClick={() => navigate(`/directory/employees/${node.id}`)}
      >
        <Avatar className={level === 0 ? 'h-12 w-12' : 'h-10 w-10'}>
          <AvatarFallback className={level === 0 ? 'bg-primary text-primary-foreground' : 'bg-secondary'}>
            {getInitials(node.name)}
          </AvatarFallback>
        </Avatar>
        <div className="flex-1 min-w-0">
          <p className={`font-medium truncate ${level === 0 ? 'text-base' : 'text-sm'}`}>
            {node.name}
          </p>
          <p className="text-xs text-muted-foreground truncate">{node.title}</p>
          {node.department && (
            <Badge variant="outline" className="text-xs mt-1">{node.department}</Badge>
          )}
        </div>
        {hasChildren && (
          <Button
            variant="ghost"
            size="sm"
            className="h-8 w-8 p-0"
            onClick={(e) => {
              e.stopPropagation()
              setExpanded(!expanded)
            }}
          >
            {expanded ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
          </Button>
        )}
      </div>
      
      {hasChildren && expanded && (
        <div className="ml-8 mt-2 space-y-2 border-l-2 border-muted pl-4">
          {node.children!.map((child) => (
            <OrgNodeComponent key={child.id} node={child} level={level + 1} />
          ))}
        </div>
      )}
    </div>
  )
}

export default function OrgChartPage() {
  const navigate = useNavigate()
  
  const { data: orgData, isLoading, error } = useQuery({
    queryKey: ['org-chart'],
    queryFn: () => api.getOrgChart(),
  })
  
  const orgTree: OrgNode[] = orgData?.results || orgData || []
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" onClick={() => navigate('/directory')}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back
          </Button>
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Organization Chart</h2>
            <p className="text-muted-foreground">View the organizational hierarchy</p>
          </div>
        </div>
      </div>
      
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Users className="h-5 w-5" />
            Organizational Structure
          </CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
            </div>
          ) : error ? (
            <div className="text-center py-8">
              <p className="text-muted-foreground">Failed to load organization chart</p>
            </div>
          ) : orgTree.length === 0 ? (
            <div className="text-center py-8">
              <Users className="mx-auto h-12 w-12 text-muted-foreground" />
              <h3 className="mt-2 text-sm font-semibold">No organization data</h3>
              <p className="mt-1 text-sm text-muted-foreground">
                Organization chart data is not available yet.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {orgTree.map((node) => (
                <OrgNodeComponent key={node.id} node={node} />
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
