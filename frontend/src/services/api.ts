import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios'
import { useAuthStore } from '@/stores/auth'

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1'

// Extend config to track retry state
interface ExtendedAxiosRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean
  _isRefreshRequest?: boolean
}

class ApiClient {
  private client: AxiosInstance
  private isRefreshing = false
  private refreshSubscribers: Array<(token: string) => void> = []
  
  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    })
    
    // Request interceptor - add auth token
    this.client.interceptors.request.use((config) => {
      const token = useAuthStore.getState().accessToken
      if (token) {
        config.headers.Authorization = `Bearer ${token}`
      }
      return config
    })
    
    // Response interceptor - handle 401
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as ExtendedAxiosRequestConfig
        
        // Don't retry refresh requests or already retried requests
        if (originalRequest?._isRefreshRequest || originalRequest?._retry) {
          // Refresh failed - logout immediately
          useAuthStore.getState().logout()
          window.location.href = '/login'
          return Promise.reject(error)
        }
        
        if (error.response?.status === 401) {
          const refreshToken = useAuthStore.getState().refreshToken
          
          if (!refreshToken) {
            useAuthStore.getState().logout()
            window.location.href = '/login'
            return Promise.reject(error)
          }
          
          // If already refreshing, queue this request
          if (this.isRefreshing) {
            return new Promise((resolve) => {
              this.refreshSubscribers.push((token: string) => {
                originalRequest.headers.Authorization = `Bearer ${token}`
                resolve(this.client.request(originalRequest))
              })
            })
          }
          
          originalRequest._retry = true
          this.isRefreshing = true
          
          try {
            const response = await this.refreshToken()
            const newToken = response.access_token
            
            useAuthStore.getState().setTokens(newToken)
            
            // Notify all queued requests
            this.refreshSubscribers.forEach(cb => cb(newToken))
            this.refreshSubscribers = []
            
            // Retry original request
            originalRequest.headers.Authorization = `Bearer ${newToken}`
            return this.client.request(originalRequest)
          } catch {
            useAuthStore.getState().logout()
            window.location.href = '/login'
            return Promise.reject(error)
          } finally {
            this.isRefreshing = false
          }
        }
        return Promise.reject(error)
      }
    )
  }
  
  // Auth - Legacy (with tenant_id)
  async login(email: string, password: string, tenantId: string) {
    const response = await this.client.post('/auth/login/', { email, password }, {
      headers: { 'X-Tenant-ID': tenantId }
    })
    return response.data
  }
  
  async logout() {
    await this.client.post('/auth/logout/')
  }
  
  // OAuth/OIDC Flow (preferred)
  async getOAuthAuthorizeUrl(): Promise<{ authorization_url: string; state: string }> {
    const response = await this.client.get('/auth/oauth/authorize/')
    return response.data
  }
  
  async oauthLogout(idToken?: string): Promise<{ logout_url: string }> {
    const response = await this.client.post('/auth/oauth/logout/', { id_token: idToken })
    return response.data
  }
  
  async logoutAll() {
    const response = await this.client.post('/auth/logout-all/')
    return response.data
  }
  
  async refreshToken() {
    const { accessToken, refreshToken } = useAuthStore.getState()
    const response = await this.client.post('/auth/refresh/', {
      access_token: accessToken,
      refresh_token: refreshToken,
    }, {
      _isRefreshRequest: true,  // Mark to prevent retry loop
    } as ExtendedAxiosRequestConfig)
    return response.data
  }
  
  async getCurrentUser() {
    const response = await this.client.get('/auth/me/')
    return response.data
  }
  
  async getSessions() {
    const response = await this.client.get('/auth/sessions/')
    return response.data
  }
  
  async revokeSession(jti: string) {
    await this.client.delete(`/auth/sessions/${jti}/`)
  }
  
  // Access Requests
  async getMyRequests(params?: { status?: string }) {
    const response = await this.client.get('/access-requests/', { params })
    return response.data
  }
  
  async getRequest(id: string) {
    const response = await this.client.get(`/access-requests/${id}/`)
    return response.data
  }
  
  async createRequest(data: {
    application: string
    entitlement_ids?: string[]
    requested_resource: string
    requested_actions: string[]
    business_justification: string
    request_type?: string
    requested_end_date?: string
  }) {
    const response = await this.client.post('/access-requests/', data)
    return response.data
  }
  
  async submitRequest(id: string) {
    const response = await this.client.post(`/access-requests/${id}/submit/`)
    return response.data
  }
  
  async cancelRequest(id: string, reason?: string) {
    const response = await this.client.post(`/access-requests/${id}/cancel/`, { reason })
    return response.data
  }
  
  async getPendingApprovals() {
    const response = await this.client.get('/access-requests/pending-approvals/')
    return response.data
  }
  
  async approveRequest(id: string, comments?: string) {
    const response = await this.client.post(`/access-requests/${id}/approve/`, { comments })
    return response.data
  }
  
  async rejectRequest(id: string, comments: string) {
    const response = await this.client.post(`/access-requests/${id}/reject/`, { comments })
    return response.data
  }
  
  // Applications
  async getApplications() {
    const response = await this.client.get('/applications/apps/')
    return response.data
  }
  
  async getApplication(id: string) {
    const response = await this.client.get(`/applications/apps/${id}/`)
    return response.data
  }
  
  async getApplicationEntitlements(id: string) {
    const response = await this.client.get(`/applications/apps/${id}/entitlements/`)
    return response.data
  }
  
  async getMyAccess() {
    const response = await this.client.get('/applications/my-access/')
    return response.data
  }
  
  async getMyAccessByApplication() {
    const response = await this.client.get('/applications/my-access/by_application/')
    return response.data
  }
  
  // Certifications
  async getMyCertificationItems() {
    const response = await this.client.get('/certifications/items/pending/')
    return response.data
  }
  
  async certifyItem(id: string, justification?: string) {
    const response = await this.client.post(`/certifications/items/${id}/certify/`, { justification })
    return response.data
  }
  
  async revokeItem(id: string, justification: string) {
    const response = await this.client.post(`/certifications/items/${id}/revoke/`, { justification })
    return response.data
  }
  
  async bulkCertify(itemIds: string[], justification?: string) {
    const response = await this.client.post('/certifications/items/bulk-certify/', {
      item_ids: itemIds,
      justification,
    })
    return response.data
  }
  
  // Compliance
  async getComplianceDashboard() {
    const response = await this.client.get('/compliance/dashboard/')
    return response.data
  }
  
  async getSoDViolations() {
    const response = await this.client.get('/compliance/violations/open/')
    return response.data
  }
  
  // Employees & Directory
  async getEmployees(params?: { search?: string; department?: string; page?: number }) {
    const response = await this.client.get('/employees/', { params })
    return response.data
  }
  
  async getEmployee(id: string) {
    const response = await this.client.get(`/employees/${id}/`)
    return response.data
  }
  
  async searchEmployees(query: string) {
    const response = await this.client.get('/employees/search/', { params: { q: query } })
    return response.data
  }
  
  async getMyTeam() {
    const response = await this.client.get('/employees/my-team/')
    return response.data
  }
  
  async getDepartments() {
    const response = await this.client.get('/employees/departments/')
    return response.data
  }
  
  async getOrgChart() {
    const response = await this.client.get('/employees/org-chart/')
    return response.data
  }
  
  // Invitations
  async inviteEmployee(data: { email: string; role?: string; department?: string }) {
    const response = await this.client.post('/employees/invite/', data)
    return response.data
  }
  
  async getInvitations() {
    const response = await this.client.get('/employees/invitations/')
    return response.data
  }
  
  async cancelInvitation(id: string) {
    await this.client.delete(`/employees/invitations/${id}/`)
  }
  
  async resendInvitation(id: string) {
    const response = await this.client.post(`/employees/invitations/${id}/resend/`)
    return response.data
  }
  
  // Audit Logs
  async getAuditLogs(params?: { page?: number; action?: string; actor?: string; from_date?: string; to_date?: string }) {
    const response = await this.client.get('/audit-logs/', { params })
    return response.data
  }
  
  // Resources (OIDC Clients)
  async getResources() {
    const response = await this.client.get('/resources/')
    return response.data
  }
  
  async getResource(id: string) {
    const response = await this.client.get(`/resources/${id}/`)
    return response.data
  }
  
  async getResourceEntitlements(id: string) {
    const response = await this.client.get(`/resources/${id}/entitlements/`)
    return response.data
  }
}

export const api = new ApiClient()
