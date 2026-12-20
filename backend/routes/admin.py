"""Admin-only security and audit endpoints."""
from fastapi import APIRouter, Depends, Query
from backend.db import connection
from backend.security import require_role

router = APIRouter(prefix='/api/admin', tags=['R4 Admin & Audit'])

@router.get('/audit')
def audit_log(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0, le=100000),
    admin=Depends(require_role('admin')),
):
    """Return a paginated audit trail; never return password hashes or tokens."""
    with connection() as db:
        rows = db.execute('''
            SELECT a.id, a.user_id, u.name AS user_name, u.email AS user_email,
                   u.role AS user_role, a.action, a.target, a.created_at
            FROM audit a
            LEFT JOIN users u ON u.id = a.user_id
            ORDER BY a.id DESC LIMIT ? OFFSET ?
        ''', (limit, offset)).fetchall()
        total = db.execute('SELECT COUNT(*) FROM audit').fetchone()[0]
    return {'total': total, 'limit': limit, 'offset': offset, 'audit': [dict(row) for row in rows]}
