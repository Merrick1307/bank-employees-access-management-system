import { Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from '@/components/ui/toaster'
import { useAuthStore } from '@/stores/auth'

import Layout from '@/components/layout/Layout'
import LoginPage from '@/pages/auth/LoginPage'
import OAuthCallbackPage from '@/pages/auth/OAuthCallbackPage'
import DashboardPage from '@/pages/dashboard/DashboardPage'
import JwtDebuggerPage from '@/pages/debugger/JwtDebuggerPage'
import SessionsPage from '@/pages/settings/SessionsPage'
import EmployeeDirectoryPage from '@/pages/directory/EmployeeDirectoryPage'
import EmployeeProfilePage from '@/pages/directory/EmployeeProfilePage'
import AuditLogsPage from '@/pages/audit/AuditLogsPage'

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
          
          {/* IAM Showcase */}
          <Route path="jwt-debugger" element={<JwtDebuggerPage />} />
          <Route path="directory" element={<EmployeeDirectoryPage />} />
          <Route path="directory/employees/:id" element={<EmployeeProfilePage />} />
          <Route path="audit-logs" element={<AuditLogsPage />} />
          <Route path="sessions" element={<SessionsPage />} />
        </Route>
      </Routes>
      
      <Toaster />
    </>
  )
}

export default App
