"""Default ASGI application and opt-in clinic API composition."""

from app.core.config import Settings
from app.factory import create_app

settings = Settings()

if settings.database_enabled:
    from app.modules.admin.router import router as admin_router
    from app.modules.appointments.router import router as appointments_router
    from app.modules.auth.router import router as auth_router
    from app.modules.billing.router import router as billing_router
    from app.modules.clinic.registration import CLINIC_DATABASE_APPS
    from app.modules.clinical.router import router as clinical_router
    from app.modules.patients.router import router as patients_router
    from app.modules.pharmacy.router import router as pharmacy_router
    from app.modules.shop.router import router as shop_router

    app = create_app(
        settings,
        api_routers=(
            auth_router,
            patients_router,
            appointments_router,
            clinical_router,
            pharmacy_router,
            shop_router,
            billing_router,
            admin_router,
        ),
        database_apps=CLINIC_DATABASE_APPS,
    )
    # mount_clinic_ui(app, settings)
    app.openapi_tags = [
        {"name": "Admin Auth"},
        {"name": "Admin Dashboard"},
        {"name": "Admin Staff"},
        {"name": "Admin Settings"},
        {"name": "Admin Patients"},
        {"name": "Admin Patient Accounts"},
        {"name": "Admin Appointments"},
        {"name": "Admin Examinations"},
        {"name": "Admin Prescriptions"},
        {"name": "Admin Clinical Settings"},
        {"name": "Admin Pharmacy"},
        {"name": "Admin Shop"},
        {"name": "Shop"},
        {"name": "Admin Billing"},
        {"name": "User Auth"},
        {"name": "User Profile"},
        {"name": "User Appointments"},
        {"name": "User Examinations"},
        {"name": "User Prescriptions"},
        {"name": "User Billing"},
        {"name": "operations", "description": "Application health and readiness."},
    ]
else:
    app = create_app(settings)
