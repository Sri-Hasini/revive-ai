from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel, EmailStr, Field
from backend.db import connection, log_action
from backend.security import hash_password, verify_password, issue_token, current_user
import sqlite3, hashlib
router = APIRouter(prefix='/api/auth', tags=['Authentication'])

class Registration(BaseModel):
    name: str = Field(min_length=2,max_length=80)
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)

class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

@router.post('/register',status_code=201)
def register(data: Registration):
    with connection() as db:
        try:
            cur=db.execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',
              (data.name.strip(),str(data.email).lower(),hash_password(data.password),'user'))
        except sqlite3.IntegrityError:
            raise HTTPException(409,'Email already registered.')
        log_action(db,cur.lastrowid,'register',f'user:{cur.lastrowid}')
        token=issue_token(db,cur.lastrowid)
        return {'access_token': token,'token_type':'bearer','user':{'id':cur.lastrowid,'name':data.name.strip(),'email':str(data.email).lower(),'role':'user'}}

@router.post('/login')
def login(data: Login):
    with connection() as db:
        row=db.execute('SELECT * FROM users WHERE email=?',(str(data.email).lower(),)).fetchone()
        if not row or not verify_password(data.password,row['password_hash']):
            raise HTTPException(401,'Incorrect email or password.')
        token=issue_token(db,row['id'])
        log_action(db,row['id'],'login',f'user:{row["id"]}')
        return {'access_token':token,'token_type':'bearer','user':{'id':row['id'],'name':row['name'],'email':row['email'],'role':row['role']}}

@router.get('/me')
def me(user=Depends(current_user)):
    return {'user':user}

@router.post('/logout')
def logout(user=Depends(current_user), authorization: str | None=Header(None)):
    if authorization:
        digest=hashlib.sha256(authorization.split(' ',1)[-1].encode()).hexdigest()
        with connection() as db:
            db.execute('DELETE FROM sessions WHERE token_hash=?',(digest,))
            log_action(db,user['id'],'logout',f'user:{user["id"]}')
    return {'message':'Signed out successfully.'}
