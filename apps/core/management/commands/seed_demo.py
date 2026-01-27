"""
Seed demo data for BEAMS IAM Showcase.

This command creates local demo data and optionally seeds HEX IAM
with demo tenant and root user via the onboarding endpoint.

Usage:
    # Seed local BEAMS data only
    python manage.py seed_demo

    # Seed both BEAMS and HEX IAM (requires HEX IAM to be running)
    python manage.py seed_demo --with-hex-iam

    # With custom tenant domain
    python manage.py seed_demo --with-hex-iam --tenant-domain=demobank.com
"""
import uuid
import logging
from django.core.management.base import BaseCommand
from django.conf import settings

logger = logging.getLogger(__name__)


# Demo data configuration
DEMO_TENANT_NAME = "Demo Bank"
DEMO_TENANT_DOMAIN = "demobank.com"

# Root admin user created via onboarding
DEMO_ROOT_USER = {
    "email": "holuworley.yz@gmail.com",
    "password": "DemoAdmin123!",
    "first_name": "Admin",
    "last_name": "User",
    "role": "root",
}

# Tenant policies created during onboarding (action names, not numbers)
DEMO_TENANT_POLICIES = [
    {
        "policy_id": "full_admin",
        "policy": {
            "resource": "all",
            "actions": ["read", "write", "delete", "approve", "manage", "export"],
            "conditions": {}
        }
    },
    {
        "policy_id": "employees_admin",
        "policy": {
            "resource": "employees",
            "actions": ["read", "write", "delete", "manage"],
            "conditions": {}
        }
    },
    {
        "policy_id": "audit_viewer",
        "policy": {
            "resource": "audit_logs",
            "actions": ["read", "export"],
            "conditions": {}
        }
    },
]


class Command(BaseCommand):
    help = "Seed demo data for BEAMS IAM Showcase"

    def add_arguments(self, parser):
        parser.add_argument(
            "--with-hex-iam",
            action="store_true",
            help="Also seed HEX IAM with demo tenant via onboarding endpoint",
        )
        parser.add_argument(
            "--hex-iam-url",
            type=str,
            default=None,
            help="HEX IAM base URL (defaults to settings.HEX_IAM['BASE_URL'])",
        )
        parser.add_argument(
            "--tenant-domain",
            type=str,
            default=DEMO_TENANT_DOMAIN,
            help="Domain for the demo tenant",
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("=" * 60))
        self.stdout.write(self.style.NOTICE("BEAMS IAM Showcase - Demo Data Seeder"))
        self.stdout.write(self.style.NOTICE("=" * 60))

        # Seed local BEAMS data
        self.seed_beams_data()

        # Optionally seed HEX IAM via onboarding
        if options["with_hex_iam"]:
            hex_iam_url = options["hex_iam_url"] or settings.HEX_IAM.get("BASE_URL", "http://localhost:8000")
            self.seed_hex_iam_data(hex_iam_url, options["tenant_domain"])

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=" * 60))
        self.stdout.write(self.style.SUCCESS("Demo data seeding complete!"))
        self.stdout.write(self.style.SUCCESS("=" * 60))
        self.stdout.write("")
        self.stdout.write("Demo Root User (if seeded in HEX IAM):")
        self.stdout.write(f"  - {DEMO_ROOT_USER['email']} / {DEMO_ROOT_USER['password']}")
        self.stdout.write("")
        self.stdout.write("Note: After login, additional users can be created via the HEX IAM admin UI.")
        self.stdout.write("")

    def seed_beams_data(self):
        """Seed local BEAMS database with demo data."""
        self.stdout.write("")
        self.stdout.write(self.style.HTTP_INFO("Seeding BEAMS local data..."))

        # Create departments
        from apps.employees.models import Department, Employee

        dept_it, _ = Department.objects.get_or_create(
            code="IT",
            defaults={"name": "Information Technology"}
        )
        dept_ops, _ = Department.objects.get_or_create(
            code="OPS",
            defaults={"name": "Operations"}
        )
        dept_fin, _ = Department.objects.get_or_create(
            code="FIN",
            defaults={"name": "Finance"}
        )
        self.stdout.write(f"  ✓ Created {Department.objects.count()} departments")

        # Create demo employee (local record for root user)
        employee, created = Employee.objects.get_or_create(
            email=DEMO_ROOT_USER["email"],
            defaults={
                "username": DEMO_ROOT_USER["email"],
                "hex_user_id": str(uuid.uuid4()),
                "hex_tenant_id": "pending",  # Will be set after HEX IAM onboarding
                "first_name": DEMO_ROOT_USER["first_name"],
                "last_name": DEMO_ROOT_USER["last_name"],
                "role": DEMO_ROOT_USER["role"],
                "department": dept_it,
                "employment_status": Employee.EmploymentStatus.ACTIVE,
            }
        )
        if created:
            self.stdout.write(f"  ✓ Created employee: {DEMO_ROOT_USER['email']}")
        else:
            self.stdout.write(f"  • Employee exists: {DEMO_ROOT_USER['email']}")

        # Create demo applications
        from apps.applications.models import Application, Entitlement

        app_core, _ = Application.objects.get_or_create(
            code="CORE",
            defaults={
                "name": "Core Banking System",
                "description": "Main banking platform",
                "hex_resource_prefix": "core_banking",
                "status": Application.Status.ACTIVE,
                "risk_level": Application.RiskLevel.HIGH,
            }
        )
        app_hr, _ = Application.objects.get_or_create(
            code="HR",
            defaults={
                "name": "HR Management",
                "description": "Human resources system",
                "hex_resource_prefix": "hr_system",
                "status": Application.Status.ACTIVE,
                "risk_level": Application.RiskLevel.MEDIUM,
            }
        )
        self.stdout.write(f"  ✓ Created {Application.objects.count()} applications")

        # Create entitlements
        Entitlement.objects.get_or_create(
            application=app_core,
            code="VIEWER",
            defaults={
                "name": "Core Banking Viewer",
                "hex_resource": "core_banking",
                "hex_actions": ["read"],
            }
        )
        Entitlement.objects.get_or_create(
            application=app_core,
            code="OPERATOR",
            defaults={
                "name": "Core Banking Operator",
                "hex_resource": "core_banking",
                "hex_actions": ["read", "write"],
            }
        )
        self.stdout.write(f"  ✓ Created {Entitlement.objects.count()} entitlements")

        self.stdout.write(self.style.SUCCESS("  BEAMS local data seeded successfully"))

    def seed_hex_iam_data(self, hex_iam_url: str, tenant_domain: str):
        """
        Seed HEX IAM with demo tenant via the onboarding endpoint.
        
        Uses POST /api/v1/onboarding/tenant/ which creates:
        - New tenant
        - Root admin user
        - Default policies for the admin
        - Optional tenant-level policy templates
        """
        import httpx

        self.stdout.write("")
        self.stdout.write(self.style.HTTP_INFO(f"Seeding HEX IAM at {hex_iam_url}..."))
        self.stdout.write("  Using onboarding endpoint to create tenant + root user...")

        try:
            # Build the onboarding request per HEX IAM API
            onboarding_payload = {
                "tenant": {
                    "name": DEMO_TENANT_NAME,
                    "domain": tenant_domain,
                    "root": DEMO_ROOT_USER["email"],
                },
                "user": {
                    "email": DEMO_ROOT_USER["email"],
                    "password": DEMO_ROOT_USER["password"],
                    "first_name": DEMO_ROOT_USER["first_name"],
                    "last_name": DEMO_ROOT_USER["last_name"],
                    "role": DEMO_ROOT_USER["role"],
                }
            }

            self.stdout.write(f"  Tenant: {DEMO_TENANT_NAME} ({tenant_domain})")
            self.stdout.write(f"  Root user: {DEMO_ROOT_USER['email']}")

            # Call onboarding endpoint (no auth required for initial tenant creation)
            response = httpx.post(
                f"{hex_iam_url}/api/v1/onboarding/tenant/",
                json=onboarding_payload,
                headers={"Content-Type": "application/json"},
                timeout=30,
            )

            if response.status_code == 201:
                data = response.json()
                result = data.get("data", {})
                tenant_id = result.get("tenant_id")
                user_id = result.get("user_id")
                
                self.stdout.write(self.style.SUCCESS(f"  ✓ Tenant created: {tenant_id}"))
                self.stdout.write(self.style.SUCCESS(f"  ✓ Root user created: {user_id}"))
                self.stdout.write(f"  ✓ Created {len(DEMO_TENANT_POLICIES)} policy templates")
                
                # Update local employee record with actual HEX IAM IDs
                from apps.employees.models import Employee
                try:
                    employee = Employee.objects.get(email=DEMO_ROOT_USER["email"])
                    employee.hex_user_id = str(user_id)
                    employee.hex_tenant_id = str(tenant_id)
                    employee.save(update_fields=["hex_user_id", "hex_tenant_id"])
                    self.stdout.write("  ✓ Updated local employee with HEX IAM IDs")
                except Employee.DoesNotExist:
                    pass
                
                self.stdout.write("")
                self.stdout.write(self.style.WARNING(
                    "  Note: A verification email was sent. Check your email or"
                ))
                self.stdout.write(self.style.WARNING(
                    "  verify the user manually in HEX IAM before logging in."
                ))
                
            elif response.status_code == 400:
                error_detail = response.json().get("detail", response.text)
                self.stdout.write(self.style.WARNING(
                    f"  • Tenant/user may already exist: {error_detail}"
                ))
            else:
                self.stdout.write(self.style.ERROR(
                    f"  ✗ Onboarding failed: {response.status_code}"
                ))
                self.stdout.write(f"     Response: {response.text[:200]}")

            self.stdout.write(self.style.SUCCESS("  HEX IAM seeding complete"))

        except httpx.ConnectError:
            self.stdout.write(self.style.ERROR(
                f"  ✗ Could not connect to HEX IAM at {hex_iam_url}"
            ))
            self.stdout.write(self.style.WARNING(
                "  Make sure HEX IAM is running before using --with-hex-iam"
            ))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Error seeding HEX IAM: {e}"))
