import os
import datetime
from typing import Optional, Tuple
import jwt  # PyJWT

JWT_SECRET = os.environ.get("JWT_SIGNING_SECRET", "")
JWT_LIFETIME_MINUTES = int(os.environ.get("JWT_LIFETIME_MINUTES", "60"))

def create_token(subject: str) -> str:
    now = datetime.datetime.now(tz=datetime.timezone.utc)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + datetime.timedelta(minutes=JWT_LIFETIME_MINUTES),
        "iss": os.environ.get("APP_NAME", "secure-docker-api"),
        "nbf": now
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def verify_token(token: str) -> Tuple[bool, Optional[dict], Optional[str]]:
    try:
        decoded = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return True, decoded, None
    except jwt.ExpiredSignatureError:
        return False, None, "Token has expired"
    except jwt.InvalidTokenError:
        return False, None, "Token is invalid"
