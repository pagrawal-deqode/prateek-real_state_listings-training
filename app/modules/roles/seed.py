from sqlalchemy.orm import Session

from app.modules.roles.models import Role


DEFAULT_ROLES = [
    {
        "title": "Admin",
        "description": "System administrator"
    },
    {
        "title": "Buyer/Tenant",
        "description": "Property buyer or tenant"
    },
    {
        "title": "Owner",
        "description": "Property owner"
    },
    {
        "title": "Agent",
        "description": "Real estate agent"
    }
]


def seed_roles(db: Session):
    for role_data in DEFAULT_ROLES:
        existing_role = db.query(Role).filter(
            Role.title == role_data["title"]
        ).first()

        if not existing_role:
            db.add(
                Role(**role_data)
            )

    db.commit()