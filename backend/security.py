"""Hashed password + opaque bearer session authentication (no third-party auth service)."""
import hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
from fastapi import Header, HTTPException, Depends
from backend.db import connection, record

ITERATIONS = 340000

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    result = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, ITERATIONS)
    return f'pbkdf2_sha256${ITERATIONS}${salt.hex()}${result.hex()}'

def verify_password(password: str, encoded: str) -> bool:
    try:
        alg, iterations, salt, stored = encoded.split('$')
        if alg != 'pbkdf2_sha256': return False
        candidate = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(candidate, bytes.fromhex(stored))
    except (ValueError, TypeError):
        return False

def issue_token(db, user_id: int):
    token = secrets.token_urlsafe(40)
    digest = hashlib.sha256(token.encode()).hexdigest()
    expiry = datetime.now(timezone.utc) + timedelta(hours=12)
    db.execute('INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)', (digest, user_id, expiry.isoformat()))
    return token

def current_user(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=401, detail='Sign in to continue.')
    token = authorization.split(' ', 1)[1]
    digest = hashlib.sha256(token.encode()).hexdigest()
    with connection() as db:
        row = db.execute('SELECT u.id,u.name,u.email,u.role,s.expires_at FROM users u JOIN sessions s ON u.id=s.user_id WHERE s.token_hash=?', (digest,)).fetchone()
        if not row:
            raise HTTPException(401, 'Session expired or invalid. Please sign in again.')
        if datetime.fromisoformat(row['expires_at']) <= datetime.now(timezone.utc):
            db.execute('DELETE FROM sessions WHERE token_hash=?', (digest,))
            raise HTTPException(401, 'Session expired. Please sign in again.')
        return {k: row[k] for k in ('id','name','email','role')}

def require_role(*roles):
    def check(user=Depends(current_user)):
        if user['role'] not in roles:
            raise HTTPException(status_code=403, detail='This action is not allowed for your role.')
        return user
    return check
