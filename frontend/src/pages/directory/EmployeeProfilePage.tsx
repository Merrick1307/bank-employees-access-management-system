import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Mail, Phone, Building2, MapPin, Calendar, User, Key } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { Separator } from '@/components/ui/separator'
import { api } from '@/services/api'

export default function EmployeeProfilePage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  
  const { data: employee, isLoading, error } = useQuery({
    queryKey: ['employee', id],
    queryFn: () => api.getEmployee(id!),
    enabled: !!id,
  })
  
  if (isLoading) {
    return (
      <div className="flex justify-center py-16">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    )
  }
  
  if (error || !employee) {
    return (
      <div className="text-center py-16">
        <User className="mx-auto h-12 w-12 text-muted-foreground" />
        <h3 className="mt-2 text-lg font-semibold">Employee not found</h3>
        <Button variant="outline" onClick={() => navigate('/directory')} className="mt-4">
          Back to Directory
        </Button>
      </div>
    )
  }
  
  const getInitials = () => {
    return `${employee.first_name?.[0] || ''}${employee.last_name?.[0] || ''}`.toUpperCase() || '?'
  }
  
  return (
    <div className="space-y-6">
      <Button variant="ghost" onClick={() => navigate('/directory')}>
        <ArrowLeft className="mr-2 h-4 w-4" />
        Back to Directory
      </Button>
      
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardContent className="pt-6">
            <div className="flex flex-col items-center text-center">
              <Avatar className="h-24 w-24">
                <AvatarFallback className="bg-primary text-primary-foreground text-2xl">
                  {getInitials()}
                </AvatarFallback>
              </Avatar>
              <h2 className="mt-4 text-xl font-bold">
                {employee.first_name} {employee.last_name}
              </h2>
              <p className="text-muted-foreground">{employee.title}</p>
              <Badge className="mt-2" variant={employee.is_active ? 'default' : 'secondary'}>
                {employee.is_active ? 'Active' : 'Inactive'}
              </Badge>
              
              <Separator className="my-4" />
              
              <div className="w-full space-y-3 text-left">
                <div className="flex items-center text-sm">
                  <Mail className="mr-3 h-4 w-4 text-muted-foreground" />
                  <a href={`mailto:${employee.email}`} className="text-primary hover:underline">
                    {employee.email}
                  </a>
                </div>
                {employee.phone && (
                  <div className="flex items-center text-sm">
                    <Phone className="mr-3 h-4 w-4 text-muted-foreground" />
                    <span>{employee.phone}</span>
                  </div>
                )}
                {employee.department && (
                  <div className="flex items-center text-sm">
                    <Building2 className="mr-3 h-4 w-4 text-muted-foreground" />
                    <span>{employee.department}</span>
                  </div>
                )}
                {employee.location && (
                  <div className="flex items-center text-sm">
                    <MapPin className="mr-3 h-4 w-4 text-muted-foreground" />
                    <span>{employee.location}</span>
                  </div>
                )}
                {employee.hire_date && (
                  <div className="flex items-center text-sm">
                    <Calendar className="mr-3 h-4 w-4 text-muted-foreground" />
                    <span>Joined {new Date(employee.hire_date).toLocaleDateString()}</span>
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
        
        <div className="lg:col-span-2 space-y-6">
          {employee.manager_name && (
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Reports To</CardTitle>
              </CardHeader>
              <CardContent>
                <div
                  className="flex items-center gap-3 cursor-pointer hover:bg-muted/50 p-2 rounded-lg -m-2"
                  onClick={() => navigate(`/directory/employees/${employee.manager_id}`)}
                >
                  <Avatar>
                    <AvatarFallback className="bg-secondary">
                      {employee.manager_name.split(' ').map((n: string) => n[0]).join('').toUpperCase()}
                    </AvatarFallback>
                  </Avatar>
                  <div>
                    <p className="font-medium">{employee.manager_name}</p>
                    <p className="text-sm text-muted-foreground">{employee.manager_title || 'Manager'}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}
          
          {employee.direct_reports?.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Direct Reports</CardTitle>
                <CardDescription>{employee.direct_reports.length} team members</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid gap-3 sm:grid-cols-2">
                  {employee.direct_reports.map((report: any) => (
                    <div
                      key={report.id}
                      className="flex items-center gap-3 cursor-pointer hover:bg-muted/50 p-2 rounded-lg"
                      onClick={() => navigate(`/directory/employees/${report.id}`)}
                    >
                      <Avatar>
                        <AvatarFallback className="bg-secondary">
                          {`${report.first_name?.[0] || ''}${report.last_name?.[0] || ''}`}
                        </AvatarFallback>
                      </Avatar>
                      <div>
                        <p className="font-medium text-sm">{report.first_name} {report.last_name}</p>
                        <p className="text-xs text-muted-foreground">{report.title}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
          
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <Key className="h-5 w-5" />
                Access & Entitlements
              </CardTitle>
              <CardDescription>Resources this employee has access to</CardDescription>
            </CardHeader>
            <CardContent>
              {employee.entitlements?.length > 0 ? (
                <div className="space-y-2">
                  {employee.entitlements.map((ent: any) => (
                    <div key={ent.id} className="flex items-center justify-between p-2 bg-muted/50 rounded-lg">
                      <div>
                        <p className="font-medium text-sm">{ent.resource_name}</p>
                        <p className="text-xs text-muted-foreground">{ent.entitlement_name}</p>
                      </div>
                      <Badge variant="outline">{ent.access_level}</Badge>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted-foreground text-center py-4">
                  No entitlements assigned
                </p>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
