from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.auth.models import RevokedToken


def is_token_revoked(db: Session, jti: str) -> bool:
    token = db.scalar(
        select(RevokedToken).where(
            RevokedToken.jti == jti
        )
    )

    return token is not None


def revoke_token(
    db: Session,
    jti: str,
    user_id: int,
    token_type: str,
    expires_at: datetime
):
    existing = db.scalar(
        select(RevokedToken).where(
            RevokedToken.jti == jti
        )
    )

    if existing:
        return existing

    revoked_token = RevokedToken(
        jti=jti,
        user_id=user_id,
        token_type=token_type,
        expires_at=expires_at
    )

    db.add(revoked_token)
    db.commit()
    db.refresh(revoked_token)

    return revoked_token

def add_revoked_tokens(db: Session, tokens: list[dict]):
    """
    Add multiple tokens to the revoked-token table
    without committing the transaction.
    """

    revoked_records = []

    for token in tokens:
        existing = db.scalar(
            select(RevokedToken).where(
                RevokedToken.jti == token["jti"]
            )
        )

        if existing:
            continue

        revoked_records.append(
            RevokedToken(
                jti=token["jti"],
                user_id=token["user_id"],
                token_type=token["token_type"],
                expires_at=token["expires_at"]
            )
        )

    db.add_all(revoked_records)
    db.flush()

    return revoked_records