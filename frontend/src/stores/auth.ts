import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface User {
  userId: string
  email: string
  tenantId: string
  role: string
  permissions: Record<string, number>
}

interface AuthState {
  accessToken: string | null
  refreshToken: string | null
  idToken: string | null
  user: User | null
  isAuthenticated: boolean
  
  setTokens: (accessToken: string, refreshToken?: string, idToken?: string) => void
  setUser: (user: User) => void
  logout: () => void
  hasPermission: (resource: string, action: string) => boolean
}

const ACTION_VALUES: Record<string, number> = {
  read: 1,
  write: 2,
  delete: 4,
  approve: 8,
  reject: 16,
  execute: 32,
  assign: 64,
  manage: 128,
  export: 256,
  import: 512,
  activate: 1024,
  archive: 2048,
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      idToken: null,
      user: null,
      isAuthenticated: false,
      
      setTokens: (accessToken, refreshToken, idToken) => {
        set({
          accessToken,
          refreshToken: refreshToken || get().refreshToken,
          idToken: idToken || get().idToken,
          isAuthenticated: true,
        })
      },
      
      setUser: (user) => {
        set({ user })
      },
      
      logout: () => {
        // Clear localStorage to prevent stale token issues
        localStorage.removeItem('beams-auth')
        set({
          accessToken: null,
          refreshToken: null,
          idToken: null,
          user: null,
          isAuthenticated: false,
        })
      },
      
      hasPermission: (resource, action) => {
        const { user } = get()
        if (!user || !user.permissions) return false
        
        const resourcePermissions = user.permissions[resource] || 0
        const actionBit = ACTION_VALUES[action.toLowerCase()] || 0
        
        return (resourcePermissions & actionBit) === actionBit
      },
    }),
    {
      name: 'beams-auth',
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        idToken: state.idToken,
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)
