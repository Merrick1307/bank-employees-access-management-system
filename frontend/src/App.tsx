import { Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from '@/components/ui/toaster'
import { useAuthStore } from '@/stores/auth'

import Layout from '@/components/layout/Layout'
import LoginPage from '@/pages/auth/LoginPage'
import OAuthCallbackPage from '@/pages/auth/OAuthCallbackPage'
import DashboardPage from '@/pages/dashboard/DashboardPage'
import MyAccessPage from '@/pages/access/MyAccessPage'
import RequestAccessPage from '@/pages/access/RequestAccessPage'
import MyRequestsPage from '@/pages/access/MyRequestsPage'
import RequestDetailPage from '@/pages/access/RequestDetailPage'
import PendingApprovalsPage from '@/pages/approvals/PendingApprovalsPage'
import CertificationsPage from '@/pages/certifications/CertificationsPage'
import ResourcesPage from '@/pages/resources/ResourcesPage'
import SessionsPage from '@/pages/settings/SessionsPage'
import ComplianceDashboardPage from '@/pages/compliance/ComplianceDashboardPage'

import EmployeeDirectoryPage from '@/pages/directory/EmployeeDirectoryPage'
import EmployeeProfilePage from '@/pages/directory/EmployeeProfilePage'
import OrgChartPage from '@/pages/directory/OrgChartPage'
import InviteEmployeesPage from '@/pages/directory/InviteEmployeesPage'
import AuditLogsPage from '@/pages/audit/AuditLogsPage'

import SoDPoliciesPage from '@/pages/admin/SoDPoliciesPage'
import SoDViolationsPage from '@/pages/admin/SoDViolationsPage'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuthStore()
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  
  return <>{children}</>
}

function App() {
  return (
    <>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/auth/callback" element={<OAuthCallbackPage />} />
        
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<DashboardPage />} />
          
          {/* Access Management */}
          <Route path="my-access" element={<MyAccessPage />} />
          <Route path="request-access" element={<RequestAccessPage />} />
          <Route path="my-requests" element={<MyRequestsPage />} />
          <Route path="requests/:id" element={<RequestDetailPage />} />
          
          {/* Approvals */}
          <Route path="pending-approvals" element={<PendingApprovalsPage />} />
          
          {/* Certifications */}
          <Route path="certifications" element={<CertificationsPage />} />
          
          {/* Resources */}
          <Route path="resources" element={<ResourcesPage />} />
          
          {/* Employee Directory */}
          <Route path="directory" element={<EmployeeDirectoryPage />} />
          <Route path="directory/employees/:id" element={<EmployeeProfilePage />} />
          <Route path="directory/org-chart" element={<OrgChartPage />} />
          <Route path="directory/invite" element={<InviteEmployeesPage />} />
          
          {/* Compliance & Audit */}
          <Route path="audit-logs" element={<AuditLogsPage />} />
          <Route path="compliance" element={<ComplianceDashboardPage />} />
          <Route path="compliance/sod-policies" element={<SoDPoliciesPage />} />
          <Route path="compliance/sod-violations" element={<SoDViolationsPage />} />
          
          {/* Settings */}
          <Route path="sessions" element={<SessionsPage />} />
        </Route>
      </Routes>
      
      <Toaster />
    </>
  )
}

export default App
