"""
Run once to generate a dev API key:

    python seed_api_key.py
"""
import secrets

from app.database import SessionLocal, create_tables
from app.models import ApiKey


def seed(name: str = "dev") -> str:
    create_tables()
    db = SessionLocal()
    try:
        key = secrets.token_hex(32)
        db.add(ApiKey(key=key, name=name))
        db.commit()
        print(f"API key created ({name}): {key}")
        print("Add to requests:  X-API-Key: " + key)
        return key
    finally:
        db.close()


if __name__ == "__main__":
    seed()
