from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session

from .database import get_db
from .models import ApiKey


def get_api_key(x_api_key: str = Header(...), db: Session = Depends(get_db)) -> ApiKey:
    api_key = db.query(ApiKey).filter(ApiKey.key == x_api_key).first()
    if not api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return api_key
