# BEAMS - Bank Employee Access Management System

Enterprise-grade access management platform for banking systems, integrating with HEX IAM for authentication and authorization.

## Features

- **Access Request Workflows** - Self-service portal with multi-level approvals
- **HEX IAM Integration** - Seamless auth/authz via external IAM
- **Segregation of Duties** - SoD policy engine with violation detection
- **Access Certifications** - Periodic review campaigns for compliance
- **Comprehensive Audit** - Full audit trail for regulatory requirements
- **Application Onboarding** - Centralized management of banking systems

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

### Authentication (via HEX IAM)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login/` | Login via HEX IAM |
| POST | `/api/v1/auth/logout/` | Logout current session |
| POST | `/api/v1/auth/logout-all/` | Logout all sessions |
| POST | `/api/v1/auth/refresh/` | Refresh access token |
| GET | `/api/v1/auth/sessions/` | List active sessions |
| DELETE | `/api/v1/auth/sessions/{jti}/` | Revoke specific session |
| GET | `/api/v1/auth/me/` | Current user info |

### Access Requests

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/access-requests/` | List access requests |
| POST | `/api/v1/access-requests/` | Create new request |
| GET | `/api/v1/access-requests/{id}/` | Get request details |
| POST | `/api/v1/access-requests/{id}/submit/` | Submit for approval |
| POST | `/api/v1/access-requests/{id}/cancel/` | Cancel request |

### Approvals

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/access-requests/pending-approvals/` | My pending approvals |
| POST | `/api/v1/access-requests/{id}/approve/` | Approve request |
| POST | `/api/v1/access-requests/{id}/reject/` | Reject request |

### Applications & Entitlements

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/applications/` | List applications |
| GET | `/api/v1/applications/{id}/entitlements/` | List entitlements |

### Certifications

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/certifications/campaigns/` | List campaigns |
| GET | `/api/v1/certifications/my-items/` | My certification items |
| POST | `/api/v1/certifications/items/{id}/certify/` | Certify access |
| POST | `/api/v1/certifications/items/{id}/revoke/` | Revoke access |

### Compliance

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/compliance/sod-rules/` | List SoD rules |
| GET | `/api/v1/compliance/violations/` | List violations |
| POST | `/api/v1/compliance/violations/{id}/accept-risk/` | Accept risk |

## HEX IAM Integration

BEAMS uses HEX IAM for:

1. **Authentication** - Users login via HEX IAM, receive JWT
2. **Session Management** - Track/revoke sessions via HEX IAM
3. **Authorization** - Check permissions using embedded policy in JWT
4. **Policy Provisioning** - Create/update HEX IAM policies on access grants

### Permission Check (Local)

```python
from apps.core.hex_iam_client import hex_iam_client

# Fast local check using JWT policy
can_approve = hex_iam_client.check_permission_local(
    token, "approve", "loan_applications"
)
```

### Permission Check (API)

```python
# Real-time check via HEX IAM API
can_approve = await hex_iam_client.authorize(
    token, "approve", "loan_applications"
)
```

### Policy Provisioning

```python
# Grant access by creating HEX IAM policy
await hex_iam_client.create_policy(
    token=admin_token,
    user_id=employee.hex_user_id,
    tenant_id=tenant_id,
    policy_id="loan_viewer",
    resource="loan_applications",
    actions=["read", "export"]
)
```

## Compliance Features

### Segregation of Duties (SoD)

Define conflicting access combinations:

```python
# Example: Payment initiator cannot be payment approver
SoDRule.objects.create(
    name="Payment Initiation/Approval Conflict",
    code="SOD-PAY-001",
    severity="critical",
    side_a_description="Payment Initiator",
    side_b_description="Payment Approver",
    block_request=True,
    regulatory_reference="SOX"
)
```

### Access Certification

Schedule periodic access reviews:

```python
CertificationCampaign.objects.create(
    name="Q1 2024 Access Review",
    campaign_type="manager",
    scheduled_start=datetime(2024, 1, 1),
    scheduled_end=datetime(2024, 1, 31),
    auto_revoke_uncertified=True
)
```

## Development

### Run Tests

```bash
pytest
```

### Code Formatting

```bash
black .
ruff check .
```

## License

Proprietary - All rights reserved.
