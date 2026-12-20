"""Explicitly seed fictional accounts for a sandbox hackathon demonstration."""
import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / '.env')
from backend.db import initialize, connection
from backend.security import hash_password

DEMO = [
 ('Demo Household','user@example.com', 'user', 'DEMO_USER_PASSWORD'),
 ('Demo Partner (simulated)','partner@example.com', 'organisation', 'DEMO_ORG_PASSWORD'),
 ('Demo Admin','admin@example.com', 'admin', 'DEMO_ADMIN_PASSWORD'),
]

def main():
    initialize()
    pw = os.getenv('DEMO_PASSWORD', 'DemoPass123!')
    with connection() as db:
        for name,email,role,key in DEMO:
            val=os.getenv(key,pw)
            db.execute('INSERT OR IGNORE INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',
                       (name,email,hash_password(val),role))
            print(f'{role:14s} {email} / {"(custom from env)" if os.getenv(key) else "DemoPass123!"}')
    print('SANDBOX ONLY. Change passwords and do not seed these accounts on production.')
if __name__=='__main__':main()
