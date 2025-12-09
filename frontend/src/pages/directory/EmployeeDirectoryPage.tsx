import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Search, Users, Building2, Mail, Phone, MapPin } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { api } from '@/services/api'

interface Employee {
  id: string
  email: string
  first_name: string
  last_name: string
  role: string
  department: string
  title: string
  location: string
  phone: string
  manager_id?: string
  manager_name?: string
  is_active: boolean
}

export default function EmployeeDirectoryPage() {
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [department, setDepartment] = useState<string>('')
  
  const { data: employeesData, isLoading } = useQuery({
    queryKey: ['employees', search, department],
    queryFn: () => api.getEmployees({ search: search || undefined, department: department || undefined }),
  })
  
  const { data: departmentsData } = useQuery({
    queryKey: ['departments'],
    queryFn: () => api.getDepartments(),
  })
  
  const employees: Employee[] = employeesData?.results || employeesData || []
  const departments: string[] = departmentsData?.results || departmentsData || []
  
  const getInitials = (firstName: string, lastName: string) => {
    return `${firstName?.[0] || ''}${lastName?.[0] || ''}`.toUpperCase() || '?'
  }
  
  const getRoleBadgeVariant = (role: string) => {
    switch (role?.toLowerCase()) {
      case 'admin': return 'destructive'
      case 'manager': return 'default'
      case 'auditor': return 'secondary'
      default: return 'outline'
    }
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Employee Directory</h2>
          <p className="text-muted-foreground">Search and browse employees in your organization</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => navigate('/directory/org-chart')}>
            <Building2 className="mr-2 h-4 w-4" />
            Org Chart
          </Button>
        </div>
      </div>
      
      <Card>
        <CardHeader>
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Search by name, email, or title..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-10"
              />
            </div>
            <Select value={department} onValueChange={setDepartment}>
              <SelectTrigger className="w-[200px]">
                <SelectValue placeholder="All Departments" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">All Departments</SelectItem>
                {departments.map((dept) => (
                  <SelectItem key={dept} value={dept}>{dept}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
            </div>
          ) : employees.length === 0 ? (
            <div className="text-center py-8">
              <Users className="mx-auto h-12 w-12 text-muted-foreground" />
              <h3 className="mt-2 text-sm font-semibold text-gray-900">No employees found</h3>
              <p className="mt-1 text-sm text-muted-foreground">
                Try adjusting your search or filter criteria.
              </p>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {employees.map((employee) => (
                <Card
                  key={employee.id}
                  className="cursor-pointer hover:shadow-md transition-shadow"
                  onClick={() => navigate(`/directory/employees/${employee.id}`)}
                >
                  <CardContent className="p-4">
                    <div className="flex items-start gap-4">
                      <Avatar className="h-12 w-12">
                        <AvatarFallback className="bg-primary text-primary-foreground">
                          {getInitials(employee.first_name, employee.last_name)}
                        </AvatarFallback>
                      </Avatar>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <h3 className="font-semibold text-sm truncate">
                            {employee.first_name} {employee.last_name}
                          </h3>
                          <Badge variant={getRoleBadgeVariant(employee.role)} className="text-xs">
                            {employee.role}
                          </Badge>
                        </div>
                        <p className="text-sm text-muted-foreground truncate">{employee.title}</p>
                        <div className="mt-2 space-y-1">
                          <div className="flex items-center text-xs text-muted-foreground">
                            <Mail className="mr-1.5 h-3 w-3" />
                            <span className="truncate">{employee.email}</span>
                          </div>
                          {employee.department && (
                            <div className="flex items-center text-xs text-muted-foreground">
                              <Building2 className="mr-1.5 h-3 w-3" />
                              <span>{employee.department}</span>
                            </div>
                          )}
                          {employee.location && (
                            <div className="flex items-center text-xs text-muted-foreground">
                              <MapPin className="mr-1.5 h-3 w-3" />
                              <span>{employee.location}</span>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
