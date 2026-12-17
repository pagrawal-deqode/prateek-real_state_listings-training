from app.database import models
from app.database.session import SessionLocal
from app.modules.roles.models import Role
from app.modules.users.models import User
from app.common.enums import UserStatus
from app.core.security import hash_password
from app.modules.roles.seed import seed_roles

db = SessionLocal()

try:
    seed_roles(db)

    admin_role = db.query(Role).filter(
        Role.title == "Admin"
    ).first()

    if not admin_role:
        raise ValueError("Admin role does not exist")

    existing_admin = db.query(User).filter(
        User.email == "admin@rel.com"
    ).first()

    if existing_admin:
        print("Admin account already exists")
    else:
        admin = User(
            first_name="System",
            last_name="Admin",
            email="admin@rel.com",
            phone="9999999999",
            password_hash=hash_password("Admin@123"),
            role_id=admin_role.id,
            status=UserStatus.ACTIVE
        )

        db.add(admin)
        db.commit()

        print("Admin account created successfully")

except Exception:
        db.rollback()
        raise

finally:
    db.close()