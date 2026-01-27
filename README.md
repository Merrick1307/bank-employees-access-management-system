# BEAMS - HEX IAM Showcase Application

A demonstration application showcasing **HEX IAM** integration for authentication and authorization. BEAMS (Bank Employee Access Management System) serves as a real-world example of how applications integrate with HEX IAM's OAuth 2.0/OIDC flows and leverage embedded JWT policies for O(1) authorization.

## What This Demonstrates

| HEX IAM Feature | BEAMS Implementation |
|-----------------|----------------------|
| **OAuth 2.0 / OIDC** | Login via HEX IAM consent screen, token exchange |
| **JWT with Embedded Policy** | O(1) local permission checks without API calls |
| **Bitwise Permissions** | `hasPermission(resource, action)` using policy bits |
| **Session Management** | View/revoke sessions via HEX IAM |
| **Multi-Tenancy** | Tenant ID in JWT, scoped data access |

## Quick Demo Walkthrough

### 1. Prerequisites

Make sure you have running:
- **HEX IAM** at `http://localhost:8000`
- **PostgreSQL** and **Redis**

### 2. Setup BEAMS

```bash
# Clone and install
cd beams
poetry install
cp .env.example .env

# Configure HEX IAM connection in .env:
# HEX_IAM_URL=http://localhost:8000
# HEX_IAM_CLIENT_ID=<your-oidc-client-id>
# HEX_IAM_CLIENT_SECRET=<your-oidc-client-secret>

# Run migrations
python manage.py migrate

# Seed demo data (local only)
python manage.py seed_demo

# Or seed both BEAMS and HEX IAM with demo users
python manage.py seed_demo --with-hex-iam --admin-email=admin@hexalgon.com --admin-password=yourpass

# Start backend
python manage.py runserver 8001
```

### 3. Setup Frontend

```bash
cd frontend
npm install
npm run dev   # Runs on http://localhost:5173
```

### 4. Demo Flow

1. **Open** `http://localhost:5173`
2. **Click** "Sign in with HEX IAM" → redirects to HEX IAM consent screen
3. **Login** with demo credentials (if seeded):
   - `alice@demobank.com` / `demo123!` (admin - full access)
   - `bob@demobank.com` / `demo123!` (manager - limited access)
   - `carol@demobank.com` / `demo123!` (user - read only)
4. **Dashboard** shows your identity and permission-gated feature cards
5. **JWT Debugger** page lets you inspect your token and test permissions
6. **Sessions** page shows active sessions from HEX IAM

### 5. Key Pages to Explore

| Page | What It Shows |
|------|---------------|
| `/dashboard` | Identity info, permission-gated UI cards |
| `/jwt-debugger` | Decoded JWT, embedded policy visualization, permission tester |
| `/sessions` | HEX IAM session management |
| `/directory` | Authenticated employee list |
| `/audit-logs` | Permission-gated (requires `audit_logs:read`) |

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      BEAMS Frontend                          │
│                    (React / Next.js)                         │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                      BEAMS Backend                           │
│                   (Django + DRF + Celery)                    │
├─────────────────────────────────────────────────────────────┤
│  Apps:                                                       │
│  - core          (HEX IAM client, auth, permissions)        │
│  - employees     (Employee, Department, Groups)              │
│  - access_requests (Requests, Approvals, Provisioning)      │
│  - applications  (Apps, Entitlements, Packages)             │
│  - certifications (Campaigns, Reviews)                       │
│  - compliance    (SoD Rules, Violations, Reports)           │
│  - audit         (Audit Logs, Archives)                      │
└──────────────┬──────────────────────────┬───────────────────┘
               │                          │
┌──────────────▼──────────┐  ┌────────────▼────────────────────┐
│   BEAMS PostgreSQL      │  │         HEX IAM                  │
│   - Access requests     │  │   - Authentication               │
│   - Approvals           │  │   - JWT with embedded policies   │
│   - Certifications      │  │   - Authorization (FGA/RBA)      │
│   - SoD rules           │  │   - Session management           │
│   - Audit logs          │  │   - Policy CRUD                  │
└─────────────────────────┘  └──────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- HEX IAM running (default: http://localhost:8000)

### Backend Installation

```bash
cd beams

# Install dependencies
poetry install

# Copy environment file
cp .env.example .env
# Edit .env with your configuration

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver 8001
```

### Frontend Installation

```bash
cd beams/frontend

# Install dependencies
npm install

# Copy environment file
cp .env.example .env

# Run development server
npm run dev
```

Frontend runs on http://localhost:3000 and proxies API calls to backend.

### Start Celery Worker

```bash
celery -A config worker -l INFO
```

### Start Celery Beat (Scheduler)

```bash
celery -A config beat -l INFO
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DJANGO_SECRET_KEY` | Django secret key | - |
| `DJANGO_ENV` | Environment (development/production) | development |
| `BEAMS_DB_NAME` | PostgreSQL database name | beams |
| `BEAMS_DB_USER` | PostgreSQL user | postgres |
| `BEAMS_DB_PASSWORD` | PostgreSQL password | - |
| `BEAMS_DB_HOST` | PostgreSQL host | localhost |
| `BEAMS_DB_PORT` | PostgreSQL port | 5432 |
| `REDIS_URL` | Redis URL | redis://localhost:6379/1 |
| `HEX_IAM_URL` | HEX IAM base URL | http://localhost:8000 |
| `HEX_IAM_TENANT_ID` | Bank's tenant ID in HEX IAM | - |

## API Endpoints

### OAuth/OIDC (Primary Authentication)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/auth/oauth/authorize/` | Get HEX IAM authorization URL |
| GET | `/api/v1/auth/oauth/callback/` | OAuth callback (exchanges code for tokens) |
| POST | `/api/v1/auth/oauth/logout/` | OIDC logout |

### Session Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/logout/` | Logout current session |
| POST | `/api/v1/auth/logout-all/` | Logout all sessions |
| POST | `/api/v1/auth/refresh/` | Refresh access token |
| GET | `/api/v1/auth/sessions/` | List active sessions |
| DELETE | `/api/v1/auth/sessions/{jti}/` | Revoke specific session |
| GET | `/api/v1/auth/me/` | Current user info from token |

### Protected Endpoints (Demonstrate Authorization)

| Method | Endpoint | Required Permission |
|--------|----------|---------------------|
| GET | `/api/v1/employees/` | `employees:read` |
| GET | `/api/v1/audit/logs/` | `audit_logs:read` + `audit_logs:export` |

## HEX IAM Integration Details

### O(1) Local Permission Check (Frontend)

```typescript
// Frontend: useAuthStore hasPermission
const { hasPermission } = useAuthStore()

// Bitwise check against embedded JWT policy
const canViewAudit = hasPermission('audit_logs', 'read')  // O(1)
```

### O(1) Local Permission Check (Backend)

```python
from apps.core.hex_iam_client import hex_iam_client

# Fast local check using JWT policy - no API call
can_approve = hex_iam_client.check_permission_local(
    token, "approve", "access_requests"
)
```

### Bitwise Permission Values

HEX IAM encodes permissions as bitwise values in the JWT:

| Action | Bit Value |
|--------|-----------|
| read | 1 |
| write | 2 |
| delete | 4 |
| approve | 8 |
| manage | 16 |
| export | 32 |

**Example:** A policy value of `11` for `employees` means `read (1) + write (2) + approve (8)`.

### JWT Payload Structure

```json
{
  "iss": "https://iam.hexalgon.com",
  "aud": "beams-client-id",
  "sub": "alice@demobank.com",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "tenant_id": "demo-tenant-001",
  "role": "admin",
  "policy": {
    "employees": 63,
    "audit_logs": 33,
    "policies": 31
  },
  "iat": 1704067200,
  "exp": 1704153600,
  "jti": "unique-token-id"
}
```

### Authorization Modes

BEAMS supports two authorization modes via the `LIVE_AUTHZ` setting:

| Mode | Setting | Description |
|------|---------|-------------|
| **Local (default)** | `LIVE_AUTHZ=False` | O(1) check using embedded JWT policy. Instant, no API call. |
| **Live** | `LIVE_AUTHZ=True` | Calls HEX IAM `/authorize/authorize` endpoint. Real-time policy evaluation, revocation-aware. |

```python
# In settings
HEX_IAM = {
    "BASE_URL": "http://localhost:8000",
    "LIVE_AUTHZ": True,  # Enable real-time authorization
    "AUTHZ_CACHE_TTL": 60,  # Cache live authz results for 60 seconds
    ...
}
```

**When to use Live Authorization:**
- Critical operations (financial transactions, data exports)
- When you need real-time revocation awareness
- Attribute-based access control (ABAC) with dynamic conditions

**When to use Local Authorization:**
- UI rendering (show/hide elements)
- Non-critical read operations
- High-frequency permission checks

## Seed Script

```bash
# Seed local BEAMS data only
python manage.py seed_demo

# Seed BEAMS + HEX IAM via onboarding endpoint
python manage.py seed_demo --with-hex-iam

# With custom HEX IAM URL and tenant domain
python manage.py seed_demo --with-hex-iam \
  --hex-iam-url=http://localhost:8000 \
  --tenant-domain=demobank.com
```

**What the script creates:**

| Component | Details |
|-----------|---------|
| **Tenant** | "Demo Bank" with domain `demobank.com` |
| **Root User** | `admin@demobank.com` / `DemoAdmin123!` (role: root) |
| **Policies** | `full_admin`, `employees_admin`, `audit_viewer` templates |

The script uses HEX IAM's `/api/v1/onboarding/tenant/` endpoint which creates the tenant, root user, and policy templates in a single request.

**Note:** After onboarding, a verification email is sent. Verify the email or manually activate the user in HEX IAM before logging in. Additional users can be created via the HEX IAM admin UI.

## Development

```bash
# Run backend
python manage.py runserver 8001

# Run frontend
cd frontend && npm run dev

# Run tests
pytest
```