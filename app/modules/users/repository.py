from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.users.models import User
from app.modules.roles.models import Role

from app.common.enums import UserStatus

def get_user_by_id(db: Session, user_id: int):
    return db.scalar(
        select(User).where(User.id == user_id)
    )


def get_user_by_email(db: Session, email: str):
    return db.scalar(
        select(User).where(User.email == email)
    )


def get_user_by_phone(db: Session, phone: str):
    return db.scalar(
        select(User).where(User.phone == phone)
    )


def get_role_by_title(db: Session, title: str):
    return db.scalar(
        select(Role).where(Role.title == title)
    )


def create_user(db: Session, user_data: dict):
    user = User(**user_data)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user: User, changes: dict):
    for key, value in changes.items():
        setattr(user, key, value)

    db.commit()
    db.refresh(user)
    return user

def change_user_status(
    db: Session,
    user: User,
    new_status: UserStatus
):
    user.status = new_status

    db.commit()
    db.refresh(user)

    return user