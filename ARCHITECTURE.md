# BEAMS Architecture & Integration Guide

## System Overview

**BEAMS** (Bank Employee Access Management System) is a Django-based IGA (Identity Governance & Administration) application that integrates with **HEX IAM** for authentication and authorization.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React + Vite)                       │
│                     http://localhost:5173                            │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      BEAMS (Django REST Framework)                   │
│                     http://localhost:8001/api/v1/                    │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │    Core     │ │ Applications│ │  Access     │ │Certifications│  │
│  │  (Auth)     │ │ (Catalog)   │ │  Requests   │ │ (Review)     │  │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │  Employees  │ │ Compliance  │ │   Audit     │ │   ...       │   │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       HEX IAM (FastAPI)                              │
│                     http://localhost:8000/api/v1/                    │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │Authenticate │ │  Authorize  │ │  Policies   │ │  Sessions   │   │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         PostgreSQL Database                          │
│            (Users, Tenants, Policies, Sessions, Audit)              │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Frontend Pages

### Public Pages
| Route | Page | Description |
|-------|------|-------------|
| `/login` | `LoginPage` | User authentication |

### Protected Pages (require authentication)

#### Dashboard
| Route | Page | Description |
|-------|------|-------------|
| `/dashboard` | `DashboardPage` | Overview with stats, pending items, recent activity |

#### Access Management
| Route | Page | Description |
|-------|------|-------------|
| `/my-access` | `MyAccessPage` | View current entitlements grouped by application |
| `/request-access` | `RequestAccessPage` | Request new access to applications/entitlements |
| `/my-requests` | `MyRequestsPage` | View submitted access requests and their status |
| `/requests/:id` | `RequestDetailPage` | Detailed view of a specific request |

#### Approvals
| Route | Page | Description |
|-------|------|-------------|
| `/pending-approvals` | `PendingApprovalsPage` | Approve/reject access requests (managers) |

#### Certifications
| Route | Page | Description |
|-------|------|-------------|
| `/certifications` | `CertificationsPage` | Review and certify user access |

#### Applications
| Route | Page | Description |
|-------|------|-------------|
| `/applications` | `ApplicationsPage` | Browse application catalog |
| `/applications/onboard` | `ApplicationOnboardingPage` | Onboard new applications (admin) |

#### Compliance
| Route | Page | Description |
|-------|------|-------------|
| `/compliance` | `ComplianceDashboardPage` | Compliance metrics and overview |
| `/compliance/sod-policies` | `SoDPoliciesPage` | Manage Segregation of Duties policies |
| `/compliance/sod-violations` | `SoDViolationsPage` | View and remediate SoD violations |

#### Admin
| Route | Page | Description |
|-------|------|-------------|
| `/admin/certification-review` | `AccessCertificationReviewPage` | Bulk certification review |

#### Settings
| Route | Page | Description |
|-------|------|-------------|
| `/sessions` | `SessionsPage` | Manage active login sessions |

---

## Django API Endpoints

### Authentication (`/api/v1/auth/`)
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| POST | `/login/` | Authenticate via HEX IAM | Public |
| POST | `/logout/` | Logout current session | Authenticated |
| POST | `/logout-all/` | Logout all sessions | Authenticated |
| POST | `/refresh/` | Refresh access token | Public |
| GET | `/sessions/` | List active sessions | Authenticated |
| DELETE | `/sessions/{jti}/` | Revoke specific session | Authenticated |
| GET | `/me/` | Get current user info | Authenticated |

### Applications (`/api/v1/applications/`)
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET | `/apps/` | List all applications | Authenticated |
| GET | `/apps/{id}/` | Get application details | Authenticated |
| GET | `/apps/{id}/entitlements/` | Get application entitlements | Authenticated |
| GET | `/entitlements/` | List all entitlements | Authenticated |
| GET | `/packages/` | List access packages | Authenticated |
| GET | `/packages/recommended/` | Get recommended packages | Authenticated |
| GET | `/my-access/` | List user's entitlements | Authenticated |
| GET | `/my-access/by_application/` | Group entitlements by app | Authenticated |
| GET | `/my-access/expiring_soon/` | Entitlements expiring in 7 days | Authenticated |

### Access Requests (`/api/v1/access-requests/`)
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET | `/` | List my requests | Authenticated |
| POST | `/` | Create new request | Authenticated |
| GET | `/{id}/` | Get request details | Authenticated |
| POST | `/{id}/submit/` | Submit draft request | Owner |
| POST | `/{id}/cancel/` | Cancel request | Owner |
| GET | `/pending-approvals/` | List pending approvals | Manager |
| POST | `/{id}/approve/` | Approve request | Manager |
| POST | `/{id}/reject/` | Reject request | Manager |

### Certifications (`/api/v1/certifications/`)
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET | `/campaigns/` | List certification campaigns | Authenticated |
| GET | `/campaigns/{id}/` | Get campaign details | Authenticated |
| GET | `/items/` | List certification items | Authenticated |
| GET | `/items/pending/` | Get my pending items | Authenticated |
| POST | `/items/{id}/certify/` | Certify access | Certifier |
| POST | `/items/{id}/revoke/` | Revoke access | Certifier |
| POST | `/items/bulk-certify/` | Bulk certify items | Certifier |

### Compliance (`/api/v1/compliance/`)
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET | `/dashboard/` | Compliance metrics | Authenticated |
| GET | `/sod-rules/` | List SoD rules | Authenticated |
| GET | `/violations/` | List all violations | Compliance Officer |
| GET | `/violations/open/` | List open violations | Compliance Officer |
| GET | `/reports/` | List compliance reports | Compliance Officer |

### Employees (`/api/v1/employees/`)
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET | `/` | List employees | Authenticated |
| GET | `/{id}/` | Get employee details | Authenticated |
| GET | `/search/` | Search employees | Authenticated |
| GET | `/my-team/` | Get direct reports | Manager |
| GET | `/departments/` | List departments | Authenticated |
| GET | `/groups/` | List employee groups | Authenticated |

### Audit (`/api/v1/audit/`)
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET | `/logs/` | List audit logs | `audit_logs:read` |
| GET | `/logs/{id}/` | Get log details | `audit_logs:read` |

---

## HEX IAM Integration

### How Authentication Works

```
1. User submits credentials on LoginPage
2. Frontend calls BEAMS: POST /api/v1/auth/login/
3. BEAMS calls HEX IAM: POST /api/v1/authenticate/token
4. HEX IAM validates credentials, creates session, returns JWT
5. JWT contains embedded policy (bitwise permissions per resource)
6. Frontend stores JWT in memory/localStorage
7. All subsequent requests include: Authorization: Bearer <token>
```

### JWT Token Structure

```json
{
  "sub": "user@example.com",
  "user_id": "uuid",
  "tenant_id": "tenant-uuid",
  "role": "employee",
  "policy": {
    "applications": 3,      // READ(1) + WRITE(2) = 3
    "access_requests": 11,  // READ(1) + WRITE(2) + APPROVE(8) = 11
    "audit_logs": 257,      // READ(1) + EXPORT(256) = 257
    "certifications": 9     // READ(1) + APPROVE(8) = 9
  },
  "exp": 1733410800,
  "iat": 1733407200,
  "jti": "unique-token-id"
}
```

### Bitwise Permission Actions

```python
class Action(IntFlag):
    READ = 1        # View resources
    WRITE = 2       # Create/update resources
    DELETE = 4      # Delete resources
    APPROVE = 8     # Approve requests/certifications
    REJECT = 16     # Reject requests
    EXECUTE = 32    # Execute operations
    ASSIGN = 64     # Assign policies/roles
    MANAGE = 128    # Full management
    EXPORT = 256    # Export data
    IMPORT = 512    # Import data
    ACTIVATE = 1024 # Activate resources
    ARCHIVE = 2048  # Archive resources
```

### Permission Check Flow

```
1. Request arrives at Django endpoint
2. HexIAMAuthentication middleware:
   - Extracts JWT from Authorization header
   - Decodes token (validates signature, expiry)
   - Attaches token_data to request
3. HexIAMPermission checks:
   - Gets resource & action from view
   - Calls check_permission_local(token, action, resource)
   - Uses bitwise AND: policy[resource] & Action[action] != 0
4. If authorized, view executes
```

---

## Adding New Resources & Policies

### Step 1: Define Resource in HEX IAM

Create/update policies in HEX IAM for the new resource:

```bash
# Create policy via HEX IAM API
POST /api/v1/policies/user/{user_id}
{
  "policy_id": "loan_applications_manager",
  "resource": "loan_applications",
  "actions": ["read", "write", "approve", "reject"]
}
```

Or use bulk assign:

```bash
POST /api/v1/policies/bulk-assign
{
  "user_ids": ["user1", "user2"],
  "policy_id": "loan_applications_viewer",
  "resource": "loan_applications",
  "actions": ["read"]
}
```

### Step 2: Create Django App (if new domain)

```bash
cd beams
python manage.py startapp loan_applications
mv loan_applications apps/
```

### Step 3: Define Models

```python
# apps/loan_applications/models.py
from django.db import models
from apps.employees.models import Employee

class LoanApplication(models.Model):
    applicant = models.ForeignKey(Employee, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
```

### Step 4: Create Serializers

```python
# apps/loan_applications/serializers.py
from rest_framework import serializers
from .models import LoanApplication

class LoanApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanApplication
        fields = '__all__'
```

### Step 5: Create Views with Permission Classes

```python
# apps/loan_applications/views.py
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import HexIAMPermission, require_hex_permission
from .models import LoanApplication
from .serializers import LoanApplicationSerializer

class LoanApplicationViewSet(viewsets.ModelViewSet):
    """
    Loan application management.
    
    Required permissions:
    - list/retrieve: loan_applications:read
    - create/update: loan_applications:write
    - destroy: loan_applications:delete
    """
    serializer_class = LoanApplicationSerializer
    permission_classes = [HexIAMPermission]
    
    # Define resource for permission checks
    hex_resource = "loan_applications"
    
    def get_queryset(self):
        return LoanApplication.objects.filter(
            applicant__tenant_id=self.request.hex_token_data.tenant_id
        )
    
    @action(detail=True, methods=['post'])
    @require_hex_permission("loan_applications", "approve")
    def approve(self, request, pk=None):
        """Approve a loan application."""
        loan = self.get_object()
        loan.status = 'approved'
        loan.save()
        return Response({'status': 'approved'})
    
    @action(detail=True, methods=['post'])
    @require_hex_permission("loan_applications", "reject")
    def reject(self, request, pk=None):
        """Reject a loan application."""
        loan = self.get_object()
        loan.status = 'rejected'
        loan.save()
        return Response({'status': 'rejected'})
```

### Step 6: Register URLs

```python
# apps/loan_applications/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register("", views.LoanApplicationViewSet, basename="loan-applications")

urlpatterns = [
    path("", include(router.urls)),
]
```

```python
# config/urls.py - Add to API v1 includes
path("loan-applications/", include("apps.loan_applications.urls")),
```

### Step 7: Add Frontend API Methods

```typescript
// frontend/src/services/api.ts
class ApiClient {
  // ... existing methods ...
  
  // Loan Applications
  async getLoanApplications() {
    const response = await this.client.get('/loan-applications/')
    return response.data
  }
  
  async createLoanApplication(data: { amount: number; purpose: string }) {
    const response = await this.client.post('/loan-applications/', data)
    return response.data
  }
  
  async approveLoanApplication(id: string) {
    const response = await this.client.post(`/loan-applications/${id}/approve/`)
    return response.data
  }
  
  async rejectLoanApplication(id: string, reason: string) {
    const response = await this.client.post(`/loan-applications/${id}/reject/`, { reason })
    return response.data
  }
}
```

### Step 8: Create Frontend Page

```tsx
// frontend/src/pages/loans/LoanApplicationsPage.tsx
import { useQuery } from '@tanstack/react-query'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

export default function LoanApplicationsPage() {
  const { hasPermission } = useAuthStore()
  
  const { data, isLoading } = useQuery({
    queryKey: ['loan-applications'],
    queryFn: () => api.getLoanApplications(),
  })
  
  const loans = data?.results || data || []
  
  // Check if user can approve
  const canApprove = hasPermission('loan_applications', 'approve')
  
  return (
    <div>
      <h1>Loan Applications</h1>
      {/* Render loan list with approve/reject buttons if canApprove */}
    </div>
  )
}
```

### Step 9: Add Route

```tsx
// frontend/src/App.tsx
import LoanApplicationsPage from '@/pages/loans/LoanApplicationsPage'

// Add inside protected routes:
<Route path="loan-applications" element={<LoanApplicationsPage />} />
```

### Step 10: Update Sidebar Navigation

```tsx
// frontend/src/components/layout/Sidebar.tsx
const navItems = [
  // ... existing items ...
  { name: 'Loan Applications', href: '/loan-applications', icon: DollarSign },
]
```

---

## Permission Classes Reference

### Built-in Permission Classes

| Class | Description | Usage |
|-------|-------------|-------|
| `HexIAMPermission` | Checks `hex_resource` + HTTP method | Default for ViewSets |
| `HexIAMResourcePermission` | Explicit resource/action | `HexIAMResourcePermission("docs", "read")` |
| `IsResourceOwner` | User owns the resource | Self-service endpoints |
| `IsManager` | Has `approve` on resource | Manager-only actions |
| `IsSecurityAdmin` | Has `manage` on `policies` | Admin endpoints |
| `IsComplianceOfficer` | Has `read` + `export` on `audit_logs` | Compliance endpoints |
| `CanApproveAccessRequests` | Has `approve` on `access_requests` | Approval workflows |
| `CanCertifyAccess` | Has `approve` on `certifications` | Certification workflows |

### Decorators

```python
# Synchronous permission check (uses local JWT policy)
@require_hex_permission("resource", "action")
def my_view(self, request):
    pass

# Async permission check (calls HEX IAM API)
@require_hex_permission_async("resource", "action")
async def my_async_view(self, request):
    pass
```

---

## Frontend Permission Checking

### Auth Store

```typescript
// stores/auth.ts
const useAuthStore = create((set, get) => ({
  accessToken: null,
  permissions: {},
  
  hasPermission: (resource: string, action: string) => {
    const permissions = get().permissions
    const resourcePerms = permissions[resource] || 0
    const actionBit = ACTION_BITS[action] || 0
    return (resourcePerms & actionBit) !== 0
  },
}))
```

### Usage in Components

```tsx
function MyComponent() {
  const { hasPermission } = useAuthStore()
  
  // Check single permission
  if (hasPermission('applications', 'write')) {
    return <CreateButton />
  }
  
  // Check multiple permissions
  const canManage = hasPermission('policies', 'manage')
  const canApprove = hasPermission('access_requests', 'approve')
  
  return (
    <div>
      {canApprove && <ApprovalQueue />}
      {canManage && <AdminPanel />}
    </div>
  )
}
```

---

## Common Patterns

### Paginated Response Handling

```typescript
// Backend returns: { count, next, previous, results: [] }
// Or direct array for non-paginated endpoints

const { data } = useQuery({ queryKey: ['items'], queryFn: fetchItems })
const items = data?.results || data || []  // Handle both formats
```

### Audit Logging

```python
from apps.audit.models import AuditLog

# In any view
AuditLog.log(
    event_type=AuditLog.EventType.ACCESS_GRANTED,
    message="Access granted to user",
    actor=request.user,
    request=request,
    metadata={"resource": "loan_app_123"}
)
```

### Multi-Tenant Data Isolation

```python
def get_queryset(self):
    # Always filter by tenant from JWT
    tenant_id = self.request.hex_token_data.tenant_id
    return MyModel.objects.filter(tenant_id=tenant_id)
```

---

## Environment Configuration

### BEAMS (.env)

```env
HEX_IAM_BASE_URL=http://localhost:8000
HEX_IAM_API_VERSION=v1
HEX_IAM_TIMEOUT=30
HEX_IAM_CACHE_TTL=300
JWT_SECRET=your-shared-secret
```

### Frontend (.env)

```env
VITE_API_URL=http://localhost:8001/api/v1
```

---

## Quick Reference: Adding a New Permission

1. **HEX IAM**: Create policy with new resource/actions
2. **BEAMS View**: Set `hex_resource` and use `HexIAMPermission`
3. **Frontend**: Use `hasPermission(resource, action)` for UI gating

```python
# Example: New "reports" resource
class ReportViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [HexIAMPermission]
    hex_resource = "reports"  # Maps to policy["reports"]
    
    @action(detail=True, methods=['post'])
    @require_hex_permission("reports", "export")
    def export_pdf(self, request, pk=None):
        # Only users with reports:export can access
        pass
```

```bash
# Assign permission in HEX IAM
POST /api/v1/policies/user/{user_id}
{
  "policy_id": "report_exporter",
  "resource": "reports",
  "actions": ["read", "export"]
}
```
